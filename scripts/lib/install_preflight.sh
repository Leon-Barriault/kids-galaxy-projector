#!/usr/bin/env bash
# Preflight checks for the one-command room installer.
# Source this file. Do not run it on its own.

if [[ -n "${INSTALL_PREFLIGHT_LOADED:-}" ]]; then
  return 0
fi
INSTALL_PREFLIGHT_LOADED=1

INSTALL_MIN_DISK_MB="${INSTALL_MIN_DISK_MB:-2048}"
INSTALL_TABLET_PORT="${INSTALL_TABLET_PORT:-8443}"
INSTALL_PROJECTOR_PORT="${INSTALL_PROJECTOR_PORT:-8000}"
INSTALL_MDNS_PORT="${INSTALL_MDNS_PORT:-5353}"
# Ubuntu 22.04 ships 3.10. The room scripts and the enrollment signer use it.
INSTALL_MIN_PYTHON="${INSTALL_MIN_PYTHON:-3.10}"

kg_os_name() {
  uname -s 2>/dev/null || printf 'unknown'
}

kg_is_linux() {
  [[ "$(kg_os_name)" == "Linux" ]]
}

kg_disk_free_mb() {
  local path="${1:-.}"
  df -Pm "$path" 2>/dev/null | awk 'NR == 2 { print $4 }'
}

kg_port_in_use() {
  local port="$1"
  local proto="${2:-tcp}"
  if command -v ss >/dev/null 2>&1; then
    if [[ "$proto" == "udp" ]]; then
      ss -uln | awk '{ print $4 }' | grep -Eq "[:.]${port}$"
    else
      ss -tln | awk '{ print $4 }' | grep -Eq "[:.]${port}$"
    fi
    return
  fi
  if command -v netstat >/dev/null 2>&1; then
    if [[ "$proto" == "udp" ]]; then
      netstat -uln 2>/dev/null | awk '{ print $4 }' | grep -Eq "[:.]${port}$"
    else
      netstat -tln 2>/dev/null | awk '{ print $4 }' | grep -Eq "[:.]${port}$"
    fi
    return
  fi
  return 1
}

kg_our_stack_owns_ports() {
  command -v docker >/dev/null 2>&1 || return 1
  local running
  running="$(docker compose -f "${COMPOSE_FILE:-docker-compose.secure.yml}" \
    ps --status running --services 2>/dev/null || true)"
  # Either half counts. A first run that failed halfway must not lock out the
  # second run that would repair it.
  grep -Eqx 'mtls-gateway|houston|pi-server' <<<"$running"
}

# "ufw status" needs root. A normal user got an error, and the installer took it
# for "no firewall". The same setting is in a file everyone can read.
kg_ufw_is_active() {
  command -v ufw >/dev/null 2>&1 || return 1
  grep -qsE '^ENABLED=yes' "${UFW_CONF:-/etc/ufw/ufw.conf}"
}

kg_firewalld_is_active() {
  command -v firewall-cmd >/dev/null 2>&1 || return 1
  systemctl is-active --quiet firewalld 2>/dev/null
}

# What to do about one line of the preflight report.
kg_preflight_advice() {
  case "$1" in
    *"this user cannot use it"*)
      echo "Log out and log back in. If that does not help: sudo usermod -aG docker \"\$USER\"" ;;
    "Python "*"is needed"*)
      echo "Use Ubuntu 22.04 or newer." ;;
    *"is missing.")
      echo "Install it with: bash scripts/setup_host.sh" ;;
    "Port ${INSTALL_PROJECTOR_PORT} is already in use.")
      echo "Another program uses it. If it is the test version: docker compose down" ;;
    "Port "*)
      echo "Another program uses it. See which one: sudo ss -ltnp | grep ${INSTALL_TABLET_PORT}" ;;
    "Need at least"*)
      echo "Free some space, for example with: docker image prune" ;;
  esac
}

# Print one problem per line. Empty output means the machine can install.
kg_preflight_report() {
  local root="${1:-.}"
  if ! kg_is_linux; then
    echo "This installer runs on Linux, Raspberry Pi, or Ubuntu inside Windows."
  fi
  if ! command -v docker >/dev/null 2>&1; then
    echo "Docker is missing."
  elif ! docker info >/dev/null 2>&1; then
    echo "Docker is installed, but this user cannot use it."
  elif ! docker compose version >/dev/null 2>&1; then
    echo "Docker Compose is missing."
  fi
  if ! command -v openssl >/dev/null 2>&1; then
    echo "OpenSSL is missing."
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    echo "Python is missing."
  elif ! python3 -c "import sys; sys.exit(sys.version_info[:2] < (${INSTALL_MIN_PYTHON/./, }))"; then
    echo "Python ${INSTALL_MIN_PYTHON} or newer is needed. This computer has $(python3 -c 'import platform; print(platform.python_version())')."
  fi
  if ! command -v curl >/dev/null 2>&1; then
    echo "curl is missing."
  fi
  local free
  free="$(kg_disk_free_mb "$root")"
  if [[ -z "$free" ]]; then
    echo "Free disk space could not be measured."
  elif [[ "$free" -lt "$INSTALL_MIN_DISK_MB" ]]; then
    echo "Need at least ${INSTALL_MIN_DISK_MB} MB free. This disk has ${free} MB."
  fi
  if kg_port_in_use "$INSTALL_TABLET_PORT" tcp && ! kg_our_stack_owns_ports; then
    echo "Port ${INSTALL_TABLET_PORT} is already in use."
  fi
  if kg_port_in_use "$INSTALL_PROJECTOR_PORT" tcp && ! kg_our_stack_owns_ports; then
    echo "Port ${INSTALL_PROJECTOR_PORT} is already in use."
  fi
}

kg_preflight_ok() {
  local report
  report="$(kg_preflight_report "$1")"
  [[ -z "$report" ]]
}
