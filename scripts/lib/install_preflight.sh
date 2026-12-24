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
  docker compose -f "${COMPOSE_FILE:-docker-compose.secure.yml}" ps --status running --services 2>/dev/null \
    | grep -qx 'mtls-gateway'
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
