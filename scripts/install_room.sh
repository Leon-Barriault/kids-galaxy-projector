#!/usr/bin/env bash
# One command to install or refresh a galaxy room.
#   bash scripts/install_room.sh
#   bash scripts/install_room.sh --dry-run
#   bash scripts/install_room.sh --pull
#
# Safe to run again. Existing certificates, planets, and passwords stay.
# Private keys and certificate passwords are never printed.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/wsl.sh
source "$ROOT/scripts/lib/wsl.sh"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"
# shellcheck source=SCRIPTDIR/lib/install_preflight.sh
source "$ROOT/scripts/lib/install_preflight.sh"
cd "$ROOT"

DRY_RUN=0
PREFER_PULL=0
SKIP_FIREWALL=0

usage() {
  cat <<'EOF'
Usage: bash scripts/install_room.sh [--dry-run] [--pull] [--build] [--skip-firewall]

Check this computer, keep or make the room cards, open the local firewall
when a supported tool is present, and start the secure galaxy stack.

  --dry-run         Show the plan. Do not change the computer.
  --pull            Prefer the published GHCR image, then build if needed.
  --build           Build the image on this computer.
  --skip-firewall   Leave firewall rules alone.
  --help            Show this help.

A second run keeps the room card and the planets.
The install password stays in houston/certs/p12-password.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --pull)
      PREFER_PULL=1
      shift
      ;;
    --build)
      PREFER_PULL=0
      shift
      ;;
    --skip-firewall)
      SKIP_FIREWALL=1
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

say() {
  printf '%s\n' "$1"
}

plan() {
  say "Plan: $1"
}

GHCR_IMAGE="${KIDS_GALAXY_IMAGE:-ghcr.io/leon-barriault/kids-galaxy-projector:latest}"

say "Kids Galaxy room installer"
if [[ "$DRY_RUN" -eq 1 ]]; then
  say "Dry run. Nothing on this computer will change."
fi

if ! kg_is_linux; then
  say "On Windows, run scripts/windows/kids-galaxy-install.ps1 from PowerShell."
  exit 1
fi

if [[ "$DRY_RUN" -eq 0 ]]; then
  require_room_owner
fi

report="$(kg_preflight_report "$ROOT")"
if [[ -n "$report" ]]; then
  say "This computer is not ready:"
  while IFS= read -r problem; do
    say "- ${problem}"
    advice="$(kg_preflight_advice "$problem")"
    [[ -z "$advice" ]] || say "    ${advice}"
  done <<<"$report"
  exit 1
fi
say "Preflight checks passed."

as_root() {
  if [[ "$EUID" -eq 0 ]]; then "$@"; else sudo "$@"; fi
}

# Tablets that cannot reach the room are hard to diagnose later, so a refused
# firewall rule is said out loud instead of being skipped.
firewall_failed() {
  say "The firewall was not changed, so tablets may not reach this computer."
  say "Paste these lines, then run this installer again:"
  printf '  %s\n' "$@"
}

if [[ "$SKIP_FIREWALL" -eq 0 ]]; then
  if kg_ufw_is_active; then
    plan "allow TCP 8443 and UDP 5353 on the active ufw firewall"
    if [[ "$DRY_RUN" -eq 0 ]]; then
      if ! as_root ufw allow 8443/tcp comment 'Kids Galaxy tablet door' >/dev/null \
        || ! as_root ufw allow 5353/udp comment 'Kids Galaxy discovery' >/dev/null; then
        firewall_failed "sudo ufw allow 8443/tcp" "sudo ufw allow 5353/udp"
      fi
    fi
  elif kg_firewalld_is_active; then
    plan "allow TCP 8443 and UDP 5353 on firewalld"
    if [[ "$DRY_RUN" -eq 0 ]]; then
      if ! as_root firewall-cmd --permanent --add-port=8443/tcp --add-port=5353/udp >/dev/null \
        || ! as_root firewall-cmd --reload >/dev/null; then
        firewall_failed "sudo firewall-cmd --permanent --add-port=8443/tcp --add-port=5353/udp" \
          "sudo firewall-cmd --reload"
      fi
    fi
  else
    say "No active Linux firewall tool was found. Windows firewall rules stay on the Windows side."
  fi
fi

if is_wsl; then
  say "Ubuntu is running inside Windows."
  say "If tablets cannot connect, run the Windows firewall script as administrator."
fi

if [[ -f houston/certs/ca.crt && -f houston/certs/server.crt ]]; then
  plan "reuse the existing room cards"
else
  plan "make the room cards"
fi

if [[ "$PREFER_PULL" -eq 1 ]]; then
  plan "pull ${GHCR_IMAGE}, or build locally if the pull fails"
else
  plan "build the galaxy image on this computer"
fi
plan "start the secure compose stack"
plan "wait until the galaxy program answers"

if [[ "$DRY_RUN" -eq 1 ]]; then
  say "Dry run finished. No certificates, firewall rules, or containers were changed."
  exit 0
fi

PULLED=0
if [[ "$PREFER_PULL" -eq 1 ]]; then
  say "Trying the published image."
  if docker pull "$GHCR_IMAGE"; then
    docker tag "$GHCR_IMAGE" "$IMAGE_REF"
    PULLED=1
    say "The published image is ready."
  else
    say "The published image could not be pulled. Building on this computer."
  fi
fi

# setup_room.sh creates or reuses certificates, follows a new LAN address,
# and starts compose. It never prints the install password.
if [[ "$PULLED" -eq 1 ]]; then
  export KIDS_GALAXY_SKIP_BUILD=1
fi
bash "$ROOT/scripts/setup_room.sh"

# Without them the room still works. The script says what to paste later.
bash "$ROOT/scripts/get_app_files.sh" || true

say "The room is ready."
say "Tablets can find this computer as kids-galaxy.local or galaxy.local."
say "If discovery is blocked, enter the address by hand on the tablet."
