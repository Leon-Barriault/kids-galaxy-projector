#!/usr/bin/env bash
# Unlock the local setup page so the first manager tablet can scan a code.
# Physical presence on the room computer is required.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"

ROLE=""
SOCKET_PATH="${ENROLL_SIGNER_SOCKET:-$STATE_DIR/enroll-signer.sock}"

usage() {
  cat <<'EOF'
Usage: bash scripts/enroll_tablet.sh --role manager

Unlock the local Prepare the room page on this computer.
The page then shows a manager QR code. The code never appears on the wall.

This command must be run on the galaxy computer.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --role)
      [[ $# -ge 2 ]] || die "Add manager after --role."
      ROLE="$2"
      shift 2
      ;;
    *)
      die "Unknown option: $1. Run: bash scripts/enroll_tablet.sh --help"
      ;;
  esac
done

[[ "$ROLE" == "manager" ]] || die "Use --role manager for the first manager tablet."

mkdir -p "$STATE_DIR"
SECRET_FILE="$STATE_DIR/setup-admin.secret"
if [[ ! -f "$SECRET_FILE" ]]; then
  umask 077
  openssl rand -hex 32 >"$SECRET_FILE"
  chmod 600 "$SECRET_FILE"
fi

SETUP_CODE="$(
python3 - "$STATE_DIR" "$SECRET_FILE" <<'PY'
import fcntl
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

state_dir = Path(sys.argv[1])
secret = Path(sys.argv[2]).read_text(encoding="utf-8").strip()
path = state_dir / "enrollment.json"
lock_path = state_dir / "enrollment.lock"
payload = {"tokens": [], "tablets": [], "revoked_serials": [], "setup_unlocked_until": 0}
with open(lock_path, "a+", encoding="utf-8") as lock_file:
    fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
    if path.exists():
        payload = json.loads(path.read_text(encoding="utf-8"))
    payload["setup_unlocked_until"] = time.time() + 15 * 60
    payload["setup_unlock_hash"] = hashlib.sha256(secret.encode("utf-8")).hexdigest()
    payload.pop("setup_unlock_proof", None)
    fd, tmp_name = tempfile.mkstemp(prefix="enrollment.", suffix=".tmp", dir=state_dir)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, indent=2))
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp_name, path)
    path.chmod(0o600)
print(hashlib.sha256(secret.encode("utf-8")).hexdigest()[:8].upper())
PY
)"

echo "The setup page is unlocked for 15 minutes."
echo "On this computer, open http://127.0.0.1:8000/setup"
echo "Enter this setup code on that page: ${SETUP_CODE}"
echo "The manager code stays on this computer. It is not shown on the wall."
if [[ -S "$SOCKET_PATH" ]]; then
  echo "The enrollment signer is ready."
else
  echo "Start the room so the enrollment signer can issue the tablet card."
fi
