#!/usr/bin/env bash
# Open the manager page on this computer's own screen, not on the wall.
# It also leaves a shortcut. Running this again is safe.
# Paste this in Terminal:
#   bash scripts/open_manager.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/wsl.sh
source "$ROOT/scripts/lib/wsl.sh"
# shellcheck source=SCRIPTDIR/lib/wall.sh
source "$ROOT/scripts/lib/wall.sh"

url="http://127.0.0.1:8000/manager"

if is_wsl; then
  open_on_windows kids-galaxy-open-manager.ps1 "$url"
fi

if ! browser="$(find_wall_browser)"; then
  say_no_browser "$url"
  exit 1
fi

data="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$data/applications"
cat >"$data/applications/kids-galaxy-manager.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Kids Galaxy Manager
Name[fr]=Gestionnaire Kids Galaxy
Exec=bash "$ROOT/scripts/open_manager.sh"
Icon=$ROOT/pi-server/static/favicon.svg
Terminal=false
Categories=Education;
EOF

echo "The manager page is opening on this screen. It asks for its PIN."
echo "Kids Galaxy Manager is also in the list of applications."
# 0,0 is the corner of the main display. The wall is on the other one. A profile
# of its own keeps the page away from the wall and from saved passwords.
exec "$browser" --no-first-run --no-default-browser-check --window-position=0,0 \
  --start-maximized --user-data-dir="$data/kids-galaxy-manager" --app="$url"
