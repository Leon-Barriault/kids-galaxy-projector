#!/usr/bin/env bash
# Shared helpers for the galaxy-computer scripts.
# Source this file. Do not run it on its own.

if [[ -n "${ROOM_LIB_LOADED:-}" ]]; then
  return 0
fi
ROOM_LIB_LOADED=1

: "${ROOT:?ROOT is not set}"

# Callers read these names. They are the room contract, not local leftovers.
export COMPOSE_FILE="${COMPOSE_FILE:-$ROOT/docker-compose.secure.yml}"
export CERT_DIR="${CERTS_DIR:-$ROOT/pi-server/certs}"
export STATE_DIR="${STATE_DIR:-$ROOT/pi-server/state}"
export UPLOAD_DIR="${UPLOAD_DIR:-$ROOT/pi-server/uploads}"
export IMAGE_NAME="${IMAGE_NAME:-kids-galaxy-pi-server}"
export IMAGE_TAG="${ROOM_IMAGE_TAG:-room}"
export IMAGE_REF="${IMAGE_NAME}:${IMAGE_TAG}"
export PREVIOUS_IMAGE="${IMAGE_NAME}:previous"
export RELEASE_FILE="${STATE_DIR}/room-release.txt"
export BACKUP_DIR="${KIDS_GALAXY_BACKUP_DIR:-$HOME/kids-galaxy-backups}"
export KID_PACKAGE="com.kidsgalaxy"

# The container writes into state/ and uploads/. It runs as the owner of those
# folders, so the room works from any Linux account and not only from number 1000.
ROOM_UID="${ROOM_UID:-$(stat -c %u "$STATE_DIR" 2>/dev/null || id -u)}"
ROOM_GID="${ROOM_GID:-$(stat -c %g "$STATE_DIR" 2>/dev/null || id -g)}"
export ROOM_UID ROOM_GID

# Holiday themes change at midnight in the room. A container is on UTC, where
# midnight is 7 or 8 in the evening in Montreal.
if [[ -z "${ROOM_TZ:-}" && -L /etc/localtime ]]; then
  ROOM_TZ="$(readlink -f /etc/localtime)"
  ROOM_TZ="${ROOM_TZ#*/zoneinfo/}"
  [[ "$ROOM_TZ" == /* ]] && ROOM_TZ=""
fi
export ROOM_TZ="${ROOM_TZ:-America/Toronto}"
export KID_ADMIN="${KID_PACKAGE}/.DeviceAdminReceiver"

die() {
  echo "$1" >&2
  exit 1
}

need_cmd() {
  local cmd="$1"
  local message="$2"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    die "$message"
  fi
}

compose() {
  docker compose -f "$COMPOSE_FILE" "$@"
}

# Read KEY=value without truncating values that themselves contain '='.
card_value() {
  local file="$1"
  local key="$2"
  sed -n "s/^${key}=//p" "$file" | head -n1
}

have_docker() {
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1
}

# A room installed with sudo leaves files the galaxy program cannot read, and
# every later run without sudo then fails too.
require_room_owner() {
  if [[ "$(id -u)" -eq 0 && -n "${SUDO_USER:-}" && "$SUDO_USER" != "root" ]]; then
    echo "Run this again without sudo." >&2
    echo "The script asks for your password itself when it needs it." >&2
    exit 1
  fi
  local foreign
  foreign="$(find "$STATE_DIR" "$UPLOAD_DIR" "$CERT_DIR" ! -user "$(id -u)" -print -quit 2>/dev/null || true)"
  if [[ -n "$foreign" ]]; then
    echo "Some room files belong to another account, so the galaxy program cannot use them." >&2
    echo "Paste this line, then run the same command again:" >&2
    echo "  sudo chown -R \"\$USER\" \"$STATE_DIR\" \"$UPLOAD_DIR\" \"$CERT_DIR\"" >&2
    exit 1
  fi
}

# Whether one part of the room is running. Read the whole list before looking in
# it: "grep -q" stops at the first match, and with "pipefail" the writer's broken
# pipe then makes a running room look stopped.
service_runs() {
  local running
  running="$(compose ps --status running --services 2>/dev/null || true)"
  grep -qx -- "$1" <<<"$running"
}

# Build, then start. Docker asks the internet about the base image on every
# build, even when nothing changed, and the travel router has no internet. The
# program that is already on this computer is then the right one to start.
start_room_stack() {
  if [[ "${KIDS_GALAXY_SKIP_BUILD:-}" != "1" ]] && ! compose build; then
    if ! docker image inspect "$IMAGE_REF" >/dev/null 2>&1; then
      echo "The galaxy program could not be built, and there is no earlier copy to start."
      echo "The first installation needs the internet. Connect once, then run this again."
      return 1
    fi
    echo "The galaxy program could not be built again. That is normal without internet."
    echo "Starting the copy that is already on this computer."
  fi
  compose up -d --no-build
}
