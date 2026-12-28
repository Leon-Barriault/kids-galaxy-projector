#!/usr/bin/env bash
# Put a safety copy back on this computer.
# Paste:
#   bash scripts/restore_room.sh --from /media/usb/kids-galaxy-YYYYMMDD-HHMMSS.tar.gz.gpg
#   bash scripts/restore_room.sh --from <file> --start

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"

usage() {
  cat <<'EOF'
Usage: bash scripts/restore_room.sh --from ARCHIVE [--start] [--allow-unverified]

Put planets, ID cards, and the app key back from a safety copy.
The copy that is on the computer now is moved aside first.
Encrypted copies need BACKUP_PASSPHRASE or BACKUP_PASSPHRASE_FILE.
A matching .sha256 file is required unless --allow-unverified is set.
Add --start to start the galaxy program after the files are back.
Run it again with the same file if you need to. That is safe.
EOF
}

ARCHIVE=""
START=0
ALLOW_UNVERIFIED=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --from)
      [[ $# -ge 2 ]] || die "Add the safety-copy file after --from."
      ARCHIVE="$2"
      shift 2
      ;;
    --start)
      START=1
      shift
      ;;
    --allow-unverified)
      ALLOW_UNVERIFIED=1
      shift
      ;;
    *)
      die "Unknown option: $1. Run: bash scripts/restore_room.sh --help"
      ;;
  esac
done

[[ -n "$ARCHIVE" ]] || die "Add --from and the safety-copy file."
[[ -f "$ARCHIVE" ]] || die "That safety copy was not found."

if [[ -f "${ARCHIVE}.sha256" ]]; then
  archive_dir="$(cd "$(dirname "$ARCHIVE")" && pwd)"
  archive_name="$(basename "$ARCHIVE")"
  if ! (cd "$archive_dir" && sha256sum -c "${archive_name}.sha256" --status); then
    die "The safety copy does not match its check file. Do not use it."
  fi
  echo "The safety copy matches its check file."
elif [[ "$ALLOW_UNVERIFIED" -eq 1 ]]; then
  echo "No check file was beside the copy. Continuing because --allow-unverified was set."
else
  die "The safety copy has no check file. Add the .sha256 file, or pass --allow-unverified."
fi

work="$(mktemp -d)"
passphrase_file=""
created_passphrase_file=0
cleanup() {
  rm -rf "$work"
  if [[ "$created_passphrase_file" -eq 1 && -n "$passphrase_file" ]]; then
    rm -f "$passphrase_file"
  fi
}
trap cleanup EXIT

plain="$ARCHIVE"
if [[ "$ARCHIVE" == *.gpg ]]; then
  need_cmd gpg "GnuPG is missing. Install gnupg, then run this script again."
  if [[ -n "${BACKUP_PASSPHRASE_FILE:-}" ]]; then
    [[ -f "$BACKUP_PASSPHRASE_FILE" ]] || die "BACKUP_PASSPHRASE_FILE was not found."
    passphrase_file="$BACKUP_PASSPHRASE_FILE"
  elif [[ -n "${BACKUP_PASSPHRASE:-}" ]]; then
    umask 077
    passphrase_file="$(mktemp)"
    created_passphrase_file=1
    printf '%s\n' "$BACKUP_PASSPHRASE" >"$passphrase_file"
    chmod 600 "$passphrase_file"
  else
    die "Set BACKUP_PASSPHRASE or BACKUP_PASSPHRASE_FILE to open this safety copy."
  fi
  plain="$work/archive.tar.gz"
  gpg --batch --yes --pinentry-mode loopback \
    --passphrase-file "$passphrase_file" \
    --decrypt --output "$plain" "$ARCHIVE"
fi

python3 - "$plain" <<'PY'
import sys
import tarfile
from pathlib import Path

archive = Path(sys.argv[1])
with tarfile.open(archive, "r:gz") as tar:
    for member in tar.getmembers():
        name = member.name.replace("\\", "/")
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or name.startswith("/"):
            raise SystemExit("This safety copy has an unsafe path. Do not use it.")
        if member.issym() or member.islnk() or member.isdev() or member.isfifo():
            raise SystemExit("This safety copy has a link or special file. Do not use it.")
        if not (member.isfile() or member.isdir()):
            raise SystemExit("This safety copy has an unsupported file type. Do not use it.")
PY

if have_docker; then
  compose down --remove-orphans || true
  echo "The galaxy program is stopped."
fi

stamp="$(date +%Y%m%d-%H%M%S)"
hold="${BACKUP_DIR}/hold-${stamp}"
mkdir -p "$hold"
for path in houston/uploads houston/state houston/certs pi-server/uploads pi-server/state pi-server/certs android/release.keystore android/keystore.properties; do
  if [[ -e "$ROOT/$path" ]]; then
    mkdir -p "$hold/$(dirname "$path")"
    mv "$ROOT/$path" "$hold/$path"
  fi
done

extract="$work/extract"
mkdir -p "$extract"
tar -C "$extract" -xzf "$plain" --no-same-owner --no-same-permissions
# Copy extracted trees into place only after the archive was inspected.
# Older safety copies stored the same files under the former folder name.
server_src=""
if [[ -d "$extract/houston" ]]; then
  server_src="$extract/houston"
elif [[ -d "$extract/pi-server" ]]; then
  server_src="$extract/pi-server"
fi
if [[ -n "$server_src" ]]; then
  mkdir -p "$ROOT/houston"
  cp -a "$server_src/." "$ROOT/houston/"
fi
if [[ -d "$extract/android" ]]; then
  mkdir -p "$ROOT/android"
  cp -a "$extract/android/." "$ROOT/android/"
fi
echo "The files are back."
echo "The previous files are in ${hold}."

if [[ "$START" -eq 1 ]]; then
  if ! have_docker; then
    die "Docker is not running, so the galaxy program was not started."
  fi
  # The signer still listens on the socket that was just moved aside.
  # shellcheck source=SCRIPTDIR/lib/enroll.sh
  source "$ROOT/scripts/lib/enroll.sh"
  ensure_enrollment_runtime
  start_room_stack
  bash "$ROOT/scripts/check_room.sh"
else
  echo "Start the room with: bash scripts/setup_room.sh"
fi
