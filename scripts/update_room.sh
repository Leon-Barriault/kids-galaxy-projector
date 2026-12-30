#!/usr/bin/env bash
# Build the galaxy program again, and keep the previous copy for rollback.
# Paste one of these:
#   bash scripts/update_room.sh --version v1.4.1
#   bash scripts/update_room.sh --rebuild

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"

usage() {
  cat <<'EOF'
Usage: bash scripts/update_room.sh --version NAME
       bash scripts/update_room.sh --rebuild

--version checks out that release and builds it.
--rebuild builds the files already on this computer.
The previous program is kept. If the new one does not answer,
this command puts the previous one back.
EOF
}

VERSION=""
REBUILD=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --version)
      [[ $# -ge 2 ]] || die "Add the version name after --version."
      VERSION="$2"
      shift 2
      ;;
    --rebuild)
      REBUILD=1
      shift
      ;;
    *)
      die "Unknown option: $1. Run: bash scripts/update_room.sh --help"
      ;;
  esac
done

if [[ -n "$VERSION" && "$REBUILD" -eq 1 ]]; then
  die "Use --version or --rebuild, not both."
fi
if [[ -z "$VERSION" && "$REBUILD" -eq 0 ]]; then
  die "Add --version or --rebuild. Run: bash scripts/update_room.sh --help"
fi

need_cmd docker "Docker is missing. Install it, then run this again."
need_cmd git "Git is missing, so this computer cannot change version."
docker info >/dev/null 2>&1 || die "Docker is installed, but this user cannot use it."
require_room_owner

if ! git -C "$ROOT" rev-parse --git-dir >/dev/null 2>&1; then
  echo "This folder came from a ZIP file, so it cannot change version by itself." >&2
  echo "Make a safety copy first: bash scripts/backup_room.sh" >&2
  die "Then get the project again with git clone, and restore the copy there."
fi

if [[ -n "$(git -C "$ROOT" status --porcelain)" ]]; then
  die "This computer has unfinished changes. Ask a helper before updating."
fi

mkdir -p "$STATE_DIR"
head_now="$(git -C "$ROOT" rev-parse HEAD)"
place_now="$(git -C "$ROOT" symbolic-ref --quiet --short HEAD || echo "$head_now")"
if docker image inspect "$IMAGE_REF" >/dev/null 2>&1; then
  docker tag "$IMAGE_REF" "$PREVIOUS_IMAGE"
  echo "The current program was saved for rollback."
else
  echo "There is no current program to save. A failed update cannot roll back."
fi

umask 077
cat >"$RELEASE_FILE" <<EOF
PREVIOUS_IMAGE=${PREVIOUS_IMAGE}
GIT_HEAD=${head_now}
SAVED_AT=$(date -Is)
EOF
umask 022
chmod 600 "$RELEASE_FILE"

if [[ -n "$VERSION" ]]; then
  echo "Fetching ${VERSION}."
  if ! git -C "$ROOT" fetch origin "refs/tags/${VERSION}:refs/tags/${VERSION}" \
    && ! git -C "$ROOT" fetch origin "$VERSION"; then
    die "This computer could not download ${VERSION}."
  fi
  git -C "$ROOT" checkout --detach "$VERSION"
fi

room_version="$(git -C "$ROOT" describe --tags --always 2>/dev/null || echo dev)"
export ROOM_VERSION="$room_version"
echo "Building ${room_version}."
if ! compose build; then
  # The old program still runs. Only the files on disk moved, so put them back.
  echo "The new program could not be built. An update needs the internet."
  git -C "$ROOT" checkout --quiet "$place_now" \
    || die "The files on this computer are still the new ones. Ask a helper."
  echo "Nothing changed. The room still runs the program it had."
  exit 1
fi
# shellcheck source=SCRIPTDIR/lib/enroll.sh
source "$ROOT/scripts/lib/enroll.sh"
ensure_enrollment_runtime
# The tablet door reads its rules only when it starts. Docker would leave it running,
# because it does not see that the file with the rules is a new one.
# A program that does not start is caught by the check below, which puts the
# previous one back.
compose up -d --no-build --force-recreate --remove-orphans || true

if ! bash "$ROOT/scripts/check_room.sh"; then
  echo "The new program did not answer. Putting the previous one back."
  if docker image inspect "$PREVIOUS_IMAGE" >/dev/null 2>&1; then
    bash "$ROOT/scripts/rollback_room.sh" || true
  fi
  exit 1
fi

# Without them the room still works. The script says what to paste later.
bash "$ROOT/scripts/get_app_files.sh" || true

echo "The update is in place. If the wall looks wrong, run:"
echo "  bash scripts/rollback_room.sh"
