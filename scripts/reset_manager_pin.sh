#!/usr/bin/env bash
# Forget the PIN of the manager page on this computer.
# The next person who opens the page chooses a new one. Planets stay.
# The galaxy keeps running. Running this again is safe.
# Paste:
#   bash scripts/reset_manager_pin.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/room.sh
source "$ROOT/scripts/lib/room.sh"

page="http://127.0.0.1:8000/manager"
pin_file="$STATE_DIR/manager-page.json"

require_room_owner
if [[ ! -e "$pin_file" ]]; then
  echo "This computer has no PIN yet. Open $page and choose one."
  exit 0
fi

rm -- "$pin_file"
echo "The PIN is forgotten, and open manager pages are locked."
echo "Open $page now and choose a new one, before someone else does."
