#!/usr/bin/env bash
# The browser that shows the wall, and the switches it always needs.
# Source this file. Do not run it on its own.

# Nothing may cover the sky: no welcome page, no "make this your browser", and no
# "restore pages?" after somebody pulled the plug.
export WALL_SWITCHES=(
  --no-first-run
  --no-default-browser-check
  --hide-crash-restore-bubble
  --autoplay-policy=no-user-gesture-required
)

# Print the first browser this computer has that can draw the galaxy.
find_wall_browser() {
  local name
  for name in google-chrome google-chrome-stable chromium chromium-browser; do
    if command -v "$name" >/dev/null 2>&1; then
      printf '%s\n' "$name"
      return 0
    fi
  done
  return 1
}

say_no_browser() {
  echo "Chrome is not installed."
  echo "Install it, or open a browser yourself and go to:"
  echo "  $1"
}
