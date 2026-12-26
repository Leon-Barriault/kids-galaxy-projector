#!/bin/bash
# Start Chromium in kiosk mode for the galaxy visualization
# Ideal for projector output

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/wsl.sh
source "$ROOT/scripts/lib/wsl.sh"
# shellcheck source=SCRIPTDIR/lib/wall.sh
source "$ROOT/scripts/lib/wall.sh"
if is_wsl; then
  echo "This Ubuntu is inside Windows. It has no projector display of its own."
  echo "Run: bash scripts/open_projector.sh"
  echo "That opens Chrome on Windows."
  exit 1
fi

url="http://127.0.0.1:8000/"
if ! browser="$(find_wall_browser)"; then
  say_no_browser "$url"
  exit 1
fi

export DISPLAY="${DISPLAY:-:0}"

# Hide mouse cursor after a few seconds
if command -v unclutter >/dev/null 2>&1; then
  unclutter -idle 2 -root &
fi

# Disable screen blanking
if command -v xset >/dev/null 2>&1; then
  xset s off
  xset -dpms
  xset s noblank
fi

exec "$browser" \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --check-for-update-interval=31536000 \
  "${WALL_SWITCHES[@]}" \
  "$url" \
  2>/dev/null
