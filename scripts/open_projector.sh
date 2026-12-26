#!/usr/bin/env bash
# Open the galaxy page full screen on this computer.
# Paste this in Terminal:
#   bash scripts/open_projector.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/wsl.sh
source "$ROOT/scripts/lib/wsl.sh"
# shellcheck source=SCRIPTDIR/lib/wall.sh
source "$ROOT/scripts/lib/wall.sh"

url="${1:-http://127.0.0.1:8000/}"

if is_wsl; then
  open_on_windows kids-galaxy-open-wall.ps1 "$url"
fi

if ! browser="$(find_wall_browser)"; then
  say_no_browser "$url"
  exit 1
fi
exec "$browser" --start-fullscreen "${WALL_SWITCHES[@]}" "$url"
