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

python3 - "$STATE_DIR" "$SECRET_FILE" <<'PY'
import json
import sys
import time
from pathlib import Path

state_dir = Path(sys.argv[1])
secret = Path(sys.argv[2]).read_text(encoding="utf-8").strip()
path = state_dir / "enrollment.json"
payload = {"tokens": [], "tablets": [], "revoked_serials": [], "setup_unlocked_until": 0}
if path.exists():
    payload = json.loads(path.read_text(encoding="utf-8"))
payload["setup_unlocked_until"] = time.time() + 15 * 60
payload["setup_unlock_proof"] = secret[:8]
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
tmp.replace(path)
path.chmod(0o600)
PY

echo "The setup page is unlocked for 15 minutes."
echo "On this computer, open http://127.0.0.1:8000/setup"
echo "The manager code stays on this computer. It is not shown on the wall."
if [[ -S "$SOCKET_PATH" ]]; then
  echo "The enrollment signer is ready."
else
  echo "Start the room so the enrollment signer can issue the tablet card."
fi
