#!/usr/bin/env bash
# Build the kid app and the manager app for this room.
# Run scripts/setup_room.sh first. Then paste:
#   bash scripts/build_tablets.sh
# The first build can take about 30 minutes.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

usage() {
  cat <<'EOF'
Usage: bash scripts/build_tablets.sh [--share]

Build the kid app and the manager app.

Options:
  --share   Build them for the QR code on the page "Add a tablet".
            These two hold no ID card, so any tablet may get them. They go to
            houston/apps. On a Windows room, copy them from there to
            C:\ProgramData\KidsGalaxy\apps.
  --help    Show this help.

Without an option, each app holds the ID card of its first tablet. Install
those with a cable only.
EOF
}

SHARE=0
case "${1:-}" in
  "") ;;
  --share) SHARE=1 ;;
  --help | -h)
    usage
    exit 0
    ;;
  *)
    echo "Unknown option: $1. Run: bash scripts/build_tablets.sh --help" >&2
    exit 1
    ;;
esac

if [[ -z "${ANDROID_HOME:-}" && -d "${HOME}/Android/Sdk" ]]; then
  export ANDROID_HOME="${HOME}/Android/Sdk"
fi

need_android_tools() {
  if [[ -z "${ANDROID_HOME:-}" || ! -d "${ANDROID_HOME}" ]]; then
    echo "The Android tools are missing."
    echo "A helper must install Android Studio, then run this command again."
    exit 1
  fi
}

build_to_share() {
  need_android_tools
  # The same key signs every version. Android refuses an update with another one.
  bash scripts/create_tablet_keystore.sh
  echo "Building both apps without an ID card."
  echo "You should see BUILD SUCCESSFUL. Please wait."
  (
    cd android
    ./gradlew :app:assembleRelease :manager:assembleRelease -PkidsGalaxyWithoutCard=true
  )
  mkdir -p houston/apps
  cp android/app/build/outputs/apk/release/app-release.apk houston/apps/kids-galaxy.apk
  cp android/manager/build/outputs/apk/release/manager-release.apk \
    houston/apps/kids-galaxy-manager.apk
  # The galaxy program reads them, whichever account it runs as.
  chmod 644 houston/apps/kids-galaxy.apk houston/apps/kids-galaxy-manager.apk
  echo "Both apps are in houston/apps."
  echo "Next, open the manager page of this computer: Tablets, then Add a tablet."
}

if [[ "$SHARE" -eq 1 ]]; then
  build_to_share
  exit 0
fi

card="houston/state/room-card.txt"
if [[ ! -f "$card" ]]; then
  echo "The room card is missing."
  echo "Run this first: bash scripts/setup_room.sh"
  exit 1
fi

ADDRESS="$(sed -n 's/^ADDRESS=//p' "$card" | head -n1)"
PASSWORD="$(sed -n 's/^PASSWORD=//p' "$card" | head -n1)"

if [[ -z "$ADDRESS" || -z "$PASSWORD" ]]; then
  echo "The room card does not have an address and a password."
  echo "Run this again: bash scripts/setup_room.sh"
  exit 1
fi

need_android_tools

if [[ ! -f android/app/src/main/assets/client.p12 ]]; then
  echo "The kid ID card is missing from the app folder."
  echo "Run this first: bash scripts/setup_room.sh"
  exit 1
fi

echo "Building both apps for ${ADDRESS}."
echo "You should see BUILD SUCCESSFUL twice. Please wait."
(
  cd android
  export ORG_GRADLE_PROJECT_kidsGalaxyCertPassword="$PASSWORD"
  ./gradlew :app:assembleRelease :manager:assembleRelease \
    -PkidsGalaxyServerHost="$ADDRESS"
)

echo "Both apps are built."
echo "Next, erase the kid tablet and run: bash scripts/prepare_kid_tablet.sh"
echo "Then plug in the manager tablet and run: bash scripts/prepare_manager_tablet.sh"
