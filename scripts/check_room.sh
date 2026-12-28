#!/usr/bin/env bash
# Look at the galaxy computer and say what is wrong.
# Paste:
#   bash scripts/check_room.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"

usage() {
  cat <<'EOF'
Usage: bash scripts/check_room.sh

Check the galaxy program, the tablet door, the ID cards, disk space,
and whether a safety copy exists. Safe to run any time.
A date warning still counts as a pass. A stopped program does not.
EOF
}

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  usage
  exit 0
fi
if [[ $# -gt 0 ]]; then
  die "Unknown option: $1. Run: bash scripts/check_room.sh --help"
fi

problems=0

note() {
  echo "$1"
}

if ! command -v docker >/dev/null 2>&1; then
  note "Docker is missing."
  problems=1
elif ! docker info >/dev/null 2>&1; then
  note "Docker is installed, but this user cannot use it."
  problems=1
elif ! service_runs houston && ! service_runs pi-server; then
  note "The galaxy program is stopped."
  problems=1
else
  note "The galaxy program is running."
fi

ready=0
for _ in $(seq 1 15); do
  if curl -sf "http://127.0.0.1:8000/health" 2>/dev/null | grep -q '"status":"ok"'; then
    ready=1
    break
  fi
  sleep 1
done
if [[ "$ready" -eq 1 ]]; then
  note "The galaxy program answered ok."
else
  note "The galaxy program did not answer."
  problems=1
fi

if curl -sfk "https://127.0.0.1:8443/health" 2>/dev/null | grep -q '"status":"ok"'; then
  note "The tablet door answered ok."
else
  note "The tablet door did not answer."
  problems=1
fi

# shellcheck source=SCRIPTDIR/lib/enroll.sh
source "$ROOT/scripts/lib/enroll.sh"
if signer_answers; then
  note "New tablets can be linked with a QR code."
else
  note "Look soon. New tablets cannot be linked. Run: bash scripts/setup_room.sh"
fi

# Every other card stops with this one, and a new one means linking each tablet
# again. That takes planning, so say it early.
if [[ ! -f "$CERT_DIR/ca.crt" ]]; then
  note "The room card is missing."
  problems=1
elif ! openssl x509 -checkend 0 -noout -in "$CERT_DIR/ca.crt" >/dev/null 2>&1; then
  note "The room card is expired. No tablet can connect until a helper makes a new one."
  problems=1
elif ! openssl x509 -checkend $((90 * 24 * 3600)) -noout -in "$CERT_DIR/ca.crt" >/dev/null 2>&1; then
  note "Look soon. The room card expires within 90 days, and every tablet must be linked again."
else
  note "The room card is in date."
fi

if [[ -f "$CERT_DIR/server.crt" ]]; then
  if ! openssl x509 -checkend 0 -noout -in "$CERT_DIR/server.crt" >/dev/null 2>&1; then
    note "The address card is expired."
    problems=1
  elif ! openssl x509 -checkend $((30 * 24 * 3600)) -noout -in "$CERT_DIR/server.crt" >/dev/null 2>&1; then
    note "Look soon. The address card expires within 30 days."
  else
    note "The address card is in date."
  fi
else
  note "The address card is missing."
  problems=1
fi

# The file holds two lists: one for the tablets set up by cable, one for those
# linked with a QR code. OpenSSL reads only the first. An expired list locks out
# all of its tablets, so the earliest date is the one that counts.
cancel_list_epoch() {
  local line list="" end epoch earliest=""
  while IFS= read -r line; do
    list+="${line}"$'\n'
    [[ "$line" == "-----END X509 CRL-----" ]] || continue
    end="$(openssl crl -noout -nextupdate <<<"$list" 2>/dev/null | cut -d= -f2-)"
    epoch="$(date -d "$end" +%s 2>/dev/null)" || return 0
    if [[ -z "$earliest" || "$epoch" -lt "$earliest" ]]; then
      earliest="$epoch"
    fi
    list=""
  done <"$1"
  printf '%s' "$earliest"
}

if [[ -f "$CERT_DIR/ca.crl" ]]; then
  crl_epoch="$(cancel_list_epoch "$CERT_DIR/ca.crl")"
  now_epoch="$(date +%s)"
  if [[ -z "$crl_epoch" ]]; then
    note "The cancel list date could not be read."
    problems=1
  elif [[ "$crl_epoch" -le "$now_epoch" ]]; then
    note "The cancel list is expired. Refresh it with: bash scripts/production_certs.sh renew-crl"
    problems=1
  elif [[ $((crl_epoch - now_epoch)) -lt $((30 * 24 * 3600)) ]]; then
    note "Look soon. Refresh the cancel list with: bash scripts/production_certs.sh renew-crl"
  else
    note "The cancel list is in date."
  fi
else
  note "The cancel list is missing."
  problems=1
fi

# A tablet stops working when its own card ends, and the tablet cannot say why.
# A manager tablet linked with a QR code has one year. Print "date role" for each.
tablet_card_dates() {
  local dir end
  for dir in "$CERT_DIR"/tablets/*/; do
    [[ -f "${dir}client.crt" && "$dir" != *.revoked-* ]] || continue
    end="$(openssl x509 -in "${dir}client.crt" -noout -enddate | cut -d= -f2-)"
    printf '%s %s\n' "$(date -u -d "$end" +%Y-%m-%d)" "$(tr -d '[:space:]' <"${dir}role.txt")"
  done
  [[ -f "$CERT_DIR/enrollment-ca-db/index.txt" ]] || return 0
  # "V" is a card in use. The date is written YYMMDDHHMMSSZ.
  awk -F'\t' '$1 == "V" {
    role = ($0 ~ /OU=manager/) ? "manager" : "kid"
    printf "20%s-%s-%s %s\n", substr($2, 1, 2), substr($2, 3, 2), substr($2, 5, 2), role
  }' "$CERT_DIR/enrollment-ca-db/index.txt"
}

today="$(date -u +%Y-%m-%d)"
next_month="$(date -u -d '+30 days' +%Y-%m-%d)"
while read -r card_end card_role; do
  [[ "$card_end" > "$next_month" ]] && continue
  if [[ "$card_end" < "$today" ]]; then
    note "Look soon. A ${card_role} tablet stopped working on ${card_end}. Link it again."
  else
    note "Look soon. A ${card_role} tablet stops working on ${card_end}. Link it again before then."
  fi
done < <(tablet_card_dates | sort)

if [[ -d "$UPLOAD_DIR" ]]; then
  used="$(df -P "$UPLOAD_DIR" | awk 'NR==2 { print $5 }' | tr -d '%')"
  free_space="$(df -hP "$UPLOAD_DIR" | awk 'NR==2 { print $4 }')"
  note "Free space for planets: ${free_space}."
  if [[ "$used" -ge 90 ]]; then
    note "Look soon. The disk is almost full."
  fi
fi

newest="$(find "$BACKUP_DIR" -name 'kids-galaxy-*.tar.gz.gpg' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 || true)"
if [[ -z "$newest" ]]; then
  note "Look soon. There is no safety copy yet."
else
  note "A safety copy is on this computer."
fi

if [[ "$problems" -eq 0 ]]; then
  note "The room check passed."
  exit 0
fi
note "The room check failed."
exit 1
