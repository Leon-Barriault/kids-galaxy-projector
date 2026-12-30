#!/usr/bin/env bash
# Fetch the two tablet apps of this version, for the QR code on "Add a tablet".
# install_room.sh and update_room.sh do this by themselves. To try again, paste:
#   bash scripts/get_app_files.sh
# The room works without them: only the code that gives the app is missing.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APPS="$ROOT/houston/apps"
FILES=(kids-galaxy.apk kids-galaxy-manager.apk)

if [[ -f "$ROOT/android/keystore.properties" ]]; then
  echo "This computer signs its own tablet apps, so they were left in place."
  echo "For a new version, paste: bash scripts/build_tablets.sh --share"
  exit 0
fi

version="$(sed -n 's/^## \[\([0-9][0-9.]*\)\].*/\1/p' "$ROOT/CHANGELOG.md" | head -n1)"
address="https://github.com/Leon-Barriault/kids-galaxy-projector/releases/download/v${version}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

echo "Fetching the tablet apps of version ${version}."
for name in app-files.sha256 "${FILES[@]}"; do
  if ! curl -fsSL --retry 2 --max-time 300 -o "$work/$name" "$address/$name"; then
    echo "The tablet apps could not be downloaded. The room works without them."
    echo "With the internet on, paste: bash scripts/get_app_files.sh"
    exit 1
  fi
done
for name in "${FILES[@]}"; do
  if ! grep -E "^[0-9a-f]{64}  ${name}\$" "$work/app-files.sha256" >"$work/one" \
    || ! (cd "$work" && sha256sum --status -c one); then
    echo "A tablet app did not arrive whole, so nothing was changed."
    echo "Paste this to try again: bash scripts/get_app_files.sh"
    exit 1
  fi
done

mkdir -p "$APPS"
for name in "${FILES[@]}"; do
  install -m 644 "$work/$name" "$APPS/$name"
done
echo "Both tablet apps are ready to share."
