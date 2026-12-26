#!/bin/bash
# Kids Galaxy Projector - Create Wi-Fi Hotspot with NetworkManager
# Run with: sudo bash setup_hotspot.sh

set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/wsl.sh
source "$ROOT/scripts/lib/wsl.sh"
if is_wsl; then
  echo "This Ubuntu is inside Windows."
  echo "Ubuntu cannot own the Wi-Fi card, so this hotspot does not carry over."
  echo "Use the travel router. It keeps one address with no venue Wi-Fi."
  echo "The Windows hotspot is only a spare, and it wants a connection to share."
  exit 1
fi

SSID="KidsGalaxy"
PASSWORD_FILE="${HOTSPOT_PASSWORD_FILE:-/etc/kids-galaxy-hotspot-password}"

echo "=== Kids Galaxy Projector - Hotspot Setup ==="

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root (sudo)"
  exit 1
fi

PASSWORD="${HOTSPOT_PASSWORD:-}"
if [[ -z "$PASSWORD" && -f "$PASSWORD_FILE" ]]; then
  PASSWORD="$(tr -d '[:space:]' <"$PASSWORD_FILE")"
fi
if [[ -z "$PASSWORD" ]]; then
  PASSWORD="$(openssl rand -hex 12)"
fi

install -m 600 /dev/null "$PASSWORD_FILE"
printf '%s\n' "$PASSWORD" >"$PASSWORD_FILE"
chmod 600 "$PASSWORD_FILE"

# Install NetworkManager only when it is missing. Do not upgrade the whole system.
if ! command -v nmcli >/dev/null 2>&1; then
  apt-get update
  apt-get install -y network-manager
fi

# Ensure NetworkManager is active
systemctl enable NetworkManager
systemctl start NetworkManager

# Laptops name the card wlp2s0, wlo1 and so on. Look before touching anything,
# so a wrong guess does not cost the hotspot that already works.
IFACE="${HOTSPOT_IFACE:-$(nmcli -t -f DEVICE,TYPE device 2>/dev/null | awk -F: '$2 == "wifi" { print $1; exit }')}"
if [[ -z "$IFACE" ]]; then
  echo "This computer has no Wi-Fi card that can make a hotspot."
  echo "Use the travel router."
  exit 1
fi
echo "Using the Wi-Fi card ${IFACE}."

# Create / update hotspot
nmcli connection delete Hotspot 2>/dev/null || true

nmcli device wifi hotspot ifname "$IFACE" ssid "$SSID" password "$PASSWORD"

# Make it persistent
nmcli connection modify Hotspot connection.autoconnect yes

echo ""
echo "Hotspot created successfully!"
echo "  SSID     : $SSID"
echo "  IP       : usually 10.42.0.1"
echo ""
echo "The Wi-Fi password is in ${PASSWORD_FILE} on this computer."
echo "Write that password on the paper card. Do not paste it into chat or email."
echo "Tablets use the installed drawing app. They do not open a browser address."
echo ""
nmcli connection show Hotspot
