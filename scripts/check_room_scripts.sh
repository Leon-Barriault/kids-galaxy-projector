#!/usr/bin/env bash
# Prove the room scripts survive a real room: no internet, another Linux
# account, a restart, an update that fails.
#
# Nothing on this computer changes. The scripts run on copies of the project.
# Docker, sudo, systemctl, the firewall, the Wi-Fi tool and Chrome are stand-ins
# that write down what they were asked. The ID cards and the signer are real.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
template="$tmp/template"
export FAKE="$tmp/fake"
export HOME="$tmp/home"
export SERVER_IP=10.9.8.7
unset WSL_DISTRO_NAME SUDO_USER CHANGE_ADDRESS KIDS_GALAXY_SKIP_BUILD
export WSL_PROC_VERSION=/dev/null
export SYSTEMD_DIR="$tmp/no-systemd"
mkdir -p "$HOME" "$FAKE"

cleanup() {
  pkill -f -- "--socket $tmp/" 2>/dev/null || true
  rm -rf "$tmp"
}
trap cleanup EXIT

fail() {
  echo "$1" >&2
  exit 1
}

# -------------------- stand-ins --------------------

stand_in() {
  mkdir -p "$(dirname "$1")"
  cat >"$1"
  chmod +x "$1"
}

stand_in "$tmp/bin/docker" <<'EOF'
#!/usr/bin/env bash
# "internet" lets it build. "image" is the installed program. "running" is the room.
printf 'docker %s | uid=%s tz=%s address=%s\n' "$*" "${ROOM_UID:-}" "${ROOM_TZ:-}" "${ROOM_ADDRESS:-}" >>"$FAKE/calls"
build() {
  if [[ ! -e "$FAKE/internet" ]]; then
    echo "failed to solve: registry-1.docker.io: no such host" >&2
    exit 17
  fi
  touch "$FAKE/image"
}
case " $* " in
  *" image inspect "*) [[ -e "$FAKE/image" ]] ;;
  *" up "*)
    if [[ " $* " == *" --build "* ]]; then build; fi
    [[ -e "$FAKE/image" ]] || exit 1
    touch "$FAKE/running"
    ;;
  *" build "*) build ;;
  *" down "*) rm -f "$FAKE/running" ;;
  *" ps "*)
    if [[ -e "$FAKE/services" ]]; then
      cat "$FAKE/services"
    elif [[ -e "$FAKE/running" ]]; then
      # One line at a time. A reader that leaves after the first line used to
      # make a running room look stopped.
      echo houston
      sleep 0.05
      echo mtls-gateway
    fi
    ;;
esac
EOF

stand_in "$tmp/bin/curl" <<'EOF'
#!/usr/bin/env bash
if [[ "$*" == *releases/download/* ]]; then
  # "release" holds what the page of the version offers.
  while [[ "$1" != -o ]]; do shift; done
  printf 'download %s\n' "$3" >>"$FAKE/calls"
  cp "$FAKE/release/$(basename "$3")" "$2" 2>/dev/null || exit 22
  exit 0
fi
[[ -e "$FAKE/running" ]] || exit 7
echo '{"status":"ok"}'
EOF

stand_in "$tmp/bin/sudo" <<'EOF'
#!/usr/bin/env bash
if [[ "${1:-}" == "-n" ]]; then
  [[ -e "$FAKE/sudo-without-password" ]] || exit 1
  shift
fi
printf 'sudo %s\n' "$*" >>"$FAKE/calls"
exec "$@"
EOF

# "enable --now" and "start" leave a running service alone, like the real one.
stand_in "$tmp/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
printf 'systemctl %s\n' "$*" >>"$FAKE/calls"
unit="$SYSTEMD_DIR/kids-galaxy-enroll-signer.service"
[[ "$*" == *kids-galaxy-enroll-signer* && -f "$unit" ]] || exit 0
pid="$(cat "$FAKE/unit-pid" 2>/dev/null || true)"
alive=0
if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then alive=1; fi
case "$1" in
  restart) [[ "$alive" -eq 0 ]] || kill "$pid" ;;
  start) [[ "$alive" -eq 0 ]] || exit 0 ;;
  enable) [[ " $* " == *" --now "* && "$alive" -eq 0 ]] || exit 0 ;;
  *) exit 0 ;;
esac
command="$(sed -n 's/^ExecStart=//p' "$unit")"
eval "setsid $command </dev/null >/dev/null 2>&1 &"
echo $! >"$FAKE/unit-pid"
EOF

stand_in "$tmp/bin/ufw" <<'EOF'
#!/usr/bin/env bash
printf 'ufw %s\n' "$*" >>"$FAKE/calls"
if [[ "${1:-}" == "status" ]]; then
  echo "ERROR: You need to be root to run this script" >&2
  exit 1
fi
EOF

# These answer as another account. Every other question goes to the real "id".
real_id="$(command -v id)"
for number in 0 4242; do
  stand_in "$tmp/account-$number/id" <<EOF
#!/usr/bin/env bash
if [[ "\$*" == "-u" ]]; then echo $number; else exec "$real_id" "\$@"; fi
EOF
done

export PATH="$tmp/bin:$PATH"

# -------------------- the room under test --------------------

mkdir -p "$template/houston/uploads" "$template/houston/state"
cp -a "$ROOT/scripts" "$ROOT/deployment" "$ROOT/.gitignore" \
  "$ROOT/docker-compose.yml" "$ROOT/docker-compose.secure.yml" "$ROOT/CHANGELOG.md" "$template/"
cp -a "$ROOT/houston/app" "$template/houston/"
bash "$template/scripts/production_certs.sh" init >/dev/null 2>&1

fresh_room() {
  room="$(mktemp -d "$tmp/room-XXXX")"
  cp -a "$template/." "$room/"
  rm -rf "$FAKE"
  mkdir -p "$FAKE"
  : >"$FAKE/calls"
}

setup() {
  bash "$room/scripts/setup_room.sh"
}

signer_pids() {
  pgrep -f -- "enroll_signer.py --socket $room/houston/state/enroll-signer.sock" || true
}

# Ask it a real question, the way the galaxy program does.
signer_answers() {
  python3 - "$room/houston/state/enroll-signer.sock" <<'EOF'
import json
import socket
import sys
import time

for _ in range(40):
    try:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(5)
            client.connect(sys.argv[1])
            client.sendall(b'{"op": "fingerprint"}\n')
            sys.exit(0 if json.loads(client.makefile("rb").readline())["ok"] else 1)
    except OSError:
        time.sleep(0.1)
sys.exit("nobody is behind the signer socket")
EOF
}

# -------------------- scenarios --------------------

starts_without_internet() {
  fresh_room
  touch "$FAKE/image"
  setup
  [[ -e "$FAKE/running" ]] || fail "The installed program was not started."
}

first_install_says_it_needs_the_internet() {
  fresh_room
  if setup >"$tmp/out" 2>&1; then
    fail "A first install without internet cannot succeed."
  fi
  grep -q 'needs the internet' "$tmp/out" || fail "The reason was not said."
}

windows_sign_in_does_not_build() {
  fresh_room
  touch "$FAKE/image" "$FAKE/internet"
  WSL_DISTRO_NAME=Ubuntu bash "$room/scripts/wsl_bringup.sh"
  [[ -e "$FAKE/running" ]] || fail "The room was not started."
  if grep -q 'build' <(grep -v -- '--no-build' "$FAKE/calls"); then
    fail "Signing in to Windows built the program again."
  fi
}

inside_windows_the_server_learns_the_address() {
  fresh_room
  touch "$FAKE/image"
  WSL_DISTRO_NAME=Ubuntu setup
  local address
  address="$(sed -n 's/^ADDRESS=//p' "$room/houston/state/room-card.txt")"
  [[ -n "$address" ]] || fail "The room card has no address."
  grep -q "docker .* up .* address=${address}$" "$FAKE/calls" \
    || fail "The program was not told the address that tablets use."
  # shellcheck disable=SC2016 # The dollar sign belongs to Compose.
  grep -qF 'ROOM_ADDRESS: ${ROOM_ADDRESS:-}' "$room/docker-compose.secure.yml" \
    || fail "The program does not get the address."
  fresh_room
  touch "$FAKE/image"
  setup
  grep -q 'docker .* up .* address=$' "$FAKE/calls" \
    || fail "On Linux the program finds its own address, also after the router changed it."
}

runs_as_the_owner_of_the_room_files() {
  fresh_room
  touch "$FAKE/internet"
  setup
  local owner
  owner="$(stat -c %u "$room/houston/state")"
  grep -Eq "docker .* up .*\| uid=${owner} tz=[A-Z]" "$FAKE/calls" \
    || fail "Docker was not told who owns the room files, or which clock to follow."
  # shellcheck disable=SC2016 # The dollar signs belong to Compose.
  grep -qF 'user: "${ROOM_UID:-1000}:${ROOM_GID:-1000}"' "$room/docker-compose.secure.yml" \
    || fail "The program does not run as the owner of the room files."
}

refuses_sudo() {
  fresh_room
  touch "$FAKE/internet"
  if SUDO_USER=helper PATH="$tmp/account-0:$PATH" setup >"$tmp/out" 2>&1; then
    fail "Setup ran as root and would leave files the room cannot read."
  fi
  grep -q 'without sudo' "$tmp/out" || fail "The reason was not said."
}

forgets_the_manager_pin() {
  fresh_room
  local state="$room/houston/state"
  echo '{"pin_hash": "x"}' >"$state/manager-page.json"
  echo '{}' >"$state/galaxy_behavior.json"
  bash "$room/scripts/reset_manager_pin.sh" >"$tmp/out" 2>&1
  [[ ! -e "$state/manager-page.json" && -e "$state/galaxy_behavior.json" ]]
  grep -q "choose a new one" "$tmp/out"
  bash "$room/scripts/reset_manager_pin.sh" >"$tmp/out" 2>&1
  grep -q "has no PIN yet" "$tmp/out"
}

explains_files_of_another_account() {
  fresh_room
  touch "$FAKE/internet"
  if PATH="$tmp/account-4242:$PATH" setup >"$tmp/out" 2>&1; then
    fail "Setup went on with files it cannot use."
  fi
  grep -q 'sudo chown -R' "$tmp/out" || fail "The line that repairs it was not shown."
}

leaves_other_programs_alone() {
  fresh_room
  touch "$FAKE/internet"
  sleep 300 &
  local bystander=$!
  echo "$bystander" >"$room/houston/state/enroll-signer.pid"
  setup
  kill -0 "$bystander" 2>/dev/null || fail "Setup stopped a program that is not the signer."
  kill "$bystander"
  signer_answers || fail "The signer does not answer."
}

restarts_the_signer() {
  fresh_room
  touch "$FAKE/internet"
  if [[ "${1:-}" == "systemd" ]]; then
    export SYSTEMD_DIR="$room/units"
    mkdir -p "$SYSTEMD_DIR"
    touch "$FAKE/sudo-without-password"
  fi
  setup
  local first second
  first="$(signer_pids)"
  signer_answers || fail "The signer does not answer after the first start."
  setup
  second="$(signer_pids)"
  signer_answers || fail "The signer does not answer after the second start."
  [[ -n "$second" && "$first" != "$second" ]] || fail "The signer still runs its old files."
  [[ "$(wc -l <<<"$second")" -eq 1 ]] || fail "More than one signer is running."
}

says_when_tablets_cannot_be_linked() {
  fresh_room
  touch "$FAKE/internet"
  echo 'raise SystemExit("broken on purpose")' >"$room/scripts/enroll_signer.py"
  setup >"$tmp/out" 2>&1 || fail "The wall must start even when linking is not ready."
  grep -q 'cannot link a new tablet' "$tmp/out" || fail "The problem was hidden."
}

room_with_two_versions() {
  fresh_room
  touch "$FAKE/image" "$FAKE/running"
  git -C "$room" init -q -b main
  git -C "$room" config user.email check@example.invalid
  git -C "$room" config user.name check
  git -C "$room" add -A
  git -C "$room" commit -qm one
  git clone -q --bare "$room" "$room.origin"
  git -C "$room" remote add origin "$room.origin"
  git clone -q "$room.origin" "$room.next"
  echo two >"$room.next/VERSION"
  git -C "$room.next" add VERSION
  git -C "$room.next" -c user.name=check -c user.email=check@example.invalid commit -qm two
  git -C "$room.next" tag v2
  git -C "$room.next" push -q origin v2
}

update() {
  bash "$room/scripts/update_room.sh" "$@"
}

update_goes_in() {
  room_with_two_versions
  touch "$FAKE/internet"
  update --version v2
  [[ -f "$room/VERSION" ]] || fail "The new files are not here."
  grep -q ' up .*--force-recreate' "$FAKE/calls" || fail "The tablet door kept its old rules."
  signer_answers || fail "The signer does not answer after the update."
}

tablet_apps_come_with_an_update() {
  room_with_two_versions
  mkdir -p "$FAKE/release"
  (
    cd "$FAKE/release"
    echo kid >kids-galaxy.apk
    echo manager >kids-galaxy-manager.apk
    sha256sum -- *.apk >app-files.sha256
  )
  touch "$FAKE/internet"
  update --version v2
  [[ "$(cat "$room/houston/apps/kids-galaxy-manager.apk")" == manager ]] || fail "The apps did not come."
  [[ -z "$(git -C "$room" status --porcelain)" ]] || fail "The apps block the next update."

  echo broken >"$FAKE/release/kids-galaxy.apk"
  if bash "$room/scripts/get_app_files.sh"; then fail "A broken app was taken."; fi
  [[ "$(cat "$room/houston/apps/kids-galaxy.apk")" == kid ]] || fail "The good app was lost."

  mkdir -p "$room/android"
  touch "$room/android/keystore.properties"
  bash "$room/scripts/get_app_files.sh" | grep -q 'signs its own' || fail "Apps of another key were replaced."
}

failed_update_changes_nothing() {
  room_with_two_versions
  if update --version v2 >"$tmp/out" 2>&1; then
    fail "An update that could not be built was reported as done."
  fi
  [[ "$(git -C "$room" symbolic-ref --short HEAD)" == "main" ]] \
    || fail "The files on disk no longer match the program that runs."
  if grep -q ' up ' "$FAKE/calls"; then
    fail "The running program was touched."
  fi
  grep -q 'Nothing changed' "$tmp/out" || fail "The reader was not reassured."
}

# Until version 1.3.0 the files of the room were in pi-server/, and so was the old program.
room_of_version_1_3() {
  room_with_two_versions
  touch "$FAKE/internet"
  mkdir "$room/pi-server"
  mv "$room/houston/certs" "$room/houston/state" "$room/houston/uploads" "$room/pi-server/"
  mkdir -p "$room/houston/certs"
  echo planet >"$room/pi-server/uploads/one.png"
  room_card="$(cat "$room/pi-server/certs/ca.crt")"
}

room_is_complete() {
  [[ -f "$room/houston/uploads/one.png" ]] || fail "The planets did not come along."
  [[ "$(cat "$room/houston/certs/ca.crt")" == "$room_card" ]] || fail "The room has another card now."
  [[ -f "$room/houston/certs/server-fullchain.crt" ]] || fail "The tablet door has no card."
  signer_answers || fail "The signer does not answer."
}

old_room_moves_to_this_version() {
  room_of_version_1_3
  update --rebuild
  room_is_complete
  update --rebuild >"$tmp/out" 2>&1 || fail "The next update is refused: $(tail -n 1 "$tmp/out")"
}

# Docker makes a folder for a file that it cannot find. An old update script asked it to.
old_room_gets_its_cards_after_a_broken_update() {
  room_of_version_1_3
  mkdir "$room"/houston/certs/{ca.crt,ca.crl,server.crt,server.key,server-fullchain.crt,enrollment-ca.crt}
  setup
  room_is_complete
}

old_update_script_is_stopped_in_time() {
  local guard
  guard="$(sed -n '/^ARG ROOM_SCRIPTS/,/^$/p' "$ROOT/houston/Dockerfile" | sed '1d; s/^RUN //')"
  if ROOM_SCRIPTS=kids-galaxy-pi-server sh -c "$guard" >"$tmp/out" 2>&1; then
    fail "The update script of version 1.3.0 would start a room without cards."
  fi
  grep -q 'update_room.sh --rebuild' "$tmp/out" || fail "The next step was not said."
  local name
  for name in "" kids-galaxy-houston; do
    ROOM_SCRIPTS="$name" sh -c "$guard" || fail "The scripts of this version cannot build."
  done
  # shellcheck disable=SC2016 # The dollar sign belongs to Compose.
  grep -qF 'ROOM_SCRIPTS: ${IMAGE_NAME:-}' "$ROOT/docker-compose.secure.yml" \
    || fail "The program image does not learn which scripts build it."
}

update_explains_a_zip_folder() {
  fresh_room
  touch "$FAKE/image" "$FAKE/internet"
  if update --rebuild >"$tmp/out" 2>&1; then
    fail "A folder without history cannot be updated."
  fi
  grep -q 'ZIP' "$tmp/out" || fail "The reason was not said."
}

restore_starts_a_working_room() {
  fresh_room
  touch "$FAKE/internet"
  export BACKUP_PASSPHRASE=check KIDS_GALAXY_BACKUP_DIR="$room.backups"
  setup
  bash "$room/scripts/backup_room.sh"
  local copy
  copy="$(find "$room.backups" -name '*.gpg')"
  bash "$room/scripts/restore_room.sh" --from "$copy" --start
  signer_answers || fail "No tablet can be linked after a restore."
}

opens_the_firewall_for_an_ordinary_user() {
  fresh_room
  echo 'ENABLED=yes' >"$room/ufw.conf"
  touch "$FAKE/internet"
  UFW_CONF="$room/ufw.conf" bash "$room/scripts/install_room.sh" >"$tmp/out" 2>&1 \
    || fail "$(cat "$tmp/out")"
  grep -q '^ufw allow 8443/tcp' "$FAKE/calls" || fail "The tablet door stayed closed."
  grep -q '^ufw allow 5353/udp' "$FAKE/calls" || fail "Finding the room stayed blocked."
}

second_install_repairs_a_half_started_room() {
  fresh_room
  touch "$FAKE/internet"
  echo 'houston' >"$FAKE/services"
  stand_in "$room/ports/ss" <<'EOF'
#!/usr/bin/env bash
echo 'LISTEN 0 4096 127.0.0.1:8000 0.0.0.0:*'
EOF
  PATH="$room/ports:$PATH" bash "$room/scripts/install_room.sh" --dry-run --skip-firewall
}

every_missing_program_has_a_next_step() {
  fresh_room
  # shellcheck source=SCRIPTDIR/lib/install_preflight.sh
  source "$room/scripts/lib/install_preflight.sh"
  local problem
  for problem in 'Docker is missing.' 'Docker is installed, but this user cannot use it.' \
    'Docker Compose is missing.' 'OpenSSL is missing.' 'Python is missing.' \
    'Python 3.10 or newer is needed. This computer has 3.8.10.' 'curl is missing.' \
    'Need at least 2048 MB free. This disk has 10 MB.' \
    'Port 8443 is already in use.' 'Port 8000 is already in use.'; do
    [[ -n "$(kg_preflight_advice "$problem")" ]] || fail "No next step for: $problem"
  done
}

# Only the browser named here can be found, whatever this computer has.
wall_with_browser() {
  local browser="$1" script="$2" tool
  mkdir -p "$room/only"
  for tool in bash env dirname uname grep cat readlink mkdir tr sed; do
    ln -sf "$(command -v "$tool")" "$room/only/$tool"
  done
  if [[ -n "$browser" ]]; then
    stand_in "$room/only/$browser" <<'EOF'
#!/usr/bin/env bash
printf 'browser %s\n' "$*" >>"$FAKE/calls"
EOF
  fi
  PATH="$room/only" bash "$room/scripts/$script"
}

the_wall_opens_in_any_known_browser() {
  local browser script
  for browser in google-chrome google-chrome-stable chromium chromium-browser; do
    for script in open_projector.sh start_kiosk.sh; do
      fresh_room
      wall_with_browser "$browser" "$script"
      grep -q "^browser .*8000/" "$FAKE/calls" || fail "$script did not use $browser."
      grep -q -- '--no-first-run' "$FAKE/calls" || fail "$script lets a welcome page cover the wall."
      grep -q -- '--hide-crash-restore-bubble' "$FAKE/calls" \
        || fail "$script lets a restore question cover the wall after a power cut."
    done
  done
}

the_manager_page_opens_beside_the_wall() {
  local shortcut
  fresh_room
  wall_with_browser chromium open_manager.sh >"$tmp/out"
  grep -q -- "^browser .*--app=http://127.0.0.1:8000/manager" "$FAKE/calls"
  grep -q -- '--window-position=0,0' "$FAKE/calls" || fail "The page can open over the wall."
  grep -q -- '--user-data-dir=' "$FAKE/calls" || fail "The page shares a browser with the wall."
  shortcut="$HOME/.local/share/applications/kids-galaxy-manager.desktop"
  grep -q "$room/scripts/open_manager.sh" "$shortcut" || fail "There is no shortcut."
}

in_windows_the_scripts_open_windows() {
  local pair
  for pair in open_projector.sh:kids-galaxy-open-wall.ps1 \
    open_manager.sh:kids-galaxy-open-manager.ps1; do
    fresh_room
    stand_in "$room/windows/powershell.exe" <<'EOF'
#!/usr/bin/env bash
printf 'powershell %s\n' "$*" >>"$FAKE/calls"
exit 3
EOF
    local status=0
    WSL_DISTRO_NAME=Ubuntu PATH="$room/windows:$PATH" \
      bash "$room/scripts/${pair%%:*}" >"$tmp/out" 2>&1 || status=$?
    grep -q "${pair##*:}" "$FAKE/calls" || fail "${pair%%:*} did not start ${pair##*:}."
    [[ -f "$ROOT/scripts/windows/${pair##*:}" ]] || fail "${pair##*:} does not exist."
    [[ "$status" -eq 3 ]] || fail "${pair%%:*} hides that Windows refused."
  done
}

a_missing_browser_is_said_out_loud() {
  local script
  for script in open_projector.sh start_kiosk.sh open_manager.sh; do
    fresh_room
    if wall_with_browser "" "$script" >"$tmp/out" 2>&1; then
      fail "$script hid that there is no browser."
    fi
    grep -q 'Chrome is not installed' "$tmp/out" || fail "$script did not say why."
  done
}

hotspot_on() {
  printf '%s\n' "$1" >"$FAKE/devices"
  stand_in "$room/wifi/nmcli" <<'EOF'
#!/usr/bin/env bash
printf 'nmcli %s\n' "$*" >>"$FAKE/calls"
if [[ "$*" == "-t -f DEVICE,TYPE device" ]]; then cat "$FAKE/devices"; fi
EOF
  HOTSPOT_PASSWORD=long-enough HOTSPOT_PASSWORD_FILE="$room/hotspot-password" \
    PATH="$tmp/account-0:$room/wifi:$PATH" bash "$room/scripts/setup_hotspot.sh"
}

hotspot_finds_the_wifi_card() {
  fresh_room
  hotspot_on $'enp3s0:ethernet\nwlp2s0:wifi\nlo:loopback'
  grep -q 'hotspot ifname wlp2s0 ' "$FAKE/calls" || fail "The Wi-Fi card was not found."
}

hotspot_keeps_the_old_one_without_a_card() {
  fresh_room
  if hotspot_on 'enp3s0:ethernet'; then
    fail "There is no Wi-Fi card, so there is no hotspot."
  fi
  if grep -q 'connection delete' "$FAKE/calls"; then
    fail "The hotspot that worked was erased."
  fi
}

check_room() {
  bash "$room/scripts/check_room.sh"
}

room_check_sees_every_cancel_list() {
  fresh_room
  touch "$FAKE/image"
  setup >/dev/null 2>&1
  check_room >"$tmp/out"
  grep -q 'The cancel list is in date.' "$tmp/out" || fail "A good list was refused."
  local certs="$room/houston/certs"
  openssl ca -batch -config "$certs/enrollment-ca-db/openssl.cnf" -gencrl -crlsec 1 \
    -out "$certs/enrollment-ca.crl"
  cat "$certs/ca-root.crl" "$certs/enrollment-ca.crl" >"$certs/ca.crl"
  sleep 2
  if check_room >"$tmp/out"; then
    fail "Tablets linked with a QR code are locked out, and the check said the room is fine."
  fi
  bash "$room/scripts/production_certs.sh" renew-crl
  check_room >"$tmp/out" || fail "The renew command did not repair the cancel list."
}

room_check_sees_the_signer_and_the_room_card() {
  fresh_room
  touch "$FAKE/image"
  setup >/dev/null 2>&1
  check_room >"$tmp/out"
  grep -q 'New tablets can be linked' "$tmp/out" || fail "The signer was not looked at."
  grep -q 'The room card is in date.' "$tmp/out" || fail "The room card was not looked at."
  pkill -f -- "--socket $room/houston/state/enroll-signer.sock"
  check_room >"$tmp/out"
  grep -q 'New tablets cannot be linked' "$tmp/out" || fail "A stopped signer was not reported."
}

room_check_warns_before_a_tablet_stops() {
  fresh_room
  touch "$FAKE/image"
  setup >/dev/null 2>&1
  local index="$room/houston/certs/enrollment-ca-db/index.txt"
  local soon later
  soon="$(date -u -d '+10 days' +%y%m%d)120000Z"
  later="$(date -u -d '+200 days' +%y%m%d)120000Z"
  {
    printf 'V\t%s\t\t01\tunknown\t/O=Kids Galaxy/OU=manager/CN=tablet-a\n' "$soon"
    printf 'V\t%s\t\t02\tunknown\t/O=Kids Galaxy/OU=kid/CN=tablet-b\n' "$later"
    printf 'R\t%s\t%s\t03\tunknown\t/O=Kids Galaxy/OU=kid/CN=tablet-c\n' "$soon" "$soon"
  } >>"$index"
  check_room >"$tmp/out"
  grep -q 'A manager tablet stops working on' "$tmp/out" || fail "Nobody was warned."
  [[ "$(grep -c 'tablet stops working' "$tmp/out")" -eq 1 ]] \
    || fail "A removed tablet, or one with months left, was reported too."
}

# -------------------- run --------------------

failures=0

scenario() {
  local name="$1" status=0
  shift
  # Not inside an "if": Bash would stop looking at errors in there.
  set +e
  (
    set -e
    "$@"
  ) >"$tmp/scenario.txt" 2>&1
  status=$?
  set -e
  if [[ "$status" -eq 0 ]]; then
    echo "ok    $name"
    return
  fi
  echo "FAIL  $name"
  tail -n 6 "$tmp/scenario.txt" | sed 's/^/        /'
  failures=$((failures + 1))
}

scenario "the room starts without internet" starts_without_internet
scenario "a first install says it needs the internet" first_install_says_it_needs_the_internet
scenario "a Windows sign-in starts the installed program" windows_sign_in_does_not_build
scenario "inside Windows, the program learns the address of the room" inside_windows_the_server_learns_the_address
scenario "the program runs as the owner of the room files" runs_as_the_owner_of_the_room_files
scenario "setup refuses sudo" refuses_sudo
scenario "setup explains files of another account" explains_files_of_another_account
scenario "setup never stops another program" leaves_other_programs_alone
scenario "a forgotten manager PIN can be chosen again" forgets_the_manager_pin
scenario "setup restarts the signer" restarts_the_signer
scenario "setup restarts the signer under systemd" restarts_the_signer systemd
scenario "setup says when tablets cannot be linked" says_when_tablets_cannot_be_linked
scenario "an update goes in" update_goes_in
scenario "the tablet apps come with an update" tablet_apps_come_with_an_update
scenario "an update that cannot be built changes nothing" failed_update_changes_nothing
scenario "an update explains a ZIP folder" update_explains_a_zip_folder
scenario "a room of version 1.3.0 moves to this version" old_room_moves_to_this_version
scenario "an old room gets its cards after a broken update" old_room_gets_its_cards_after_a_broken_update
scenario "an update script of version 1.3.0 is stopped in time" old_update_script_is_stopped_in_time
scenario "a restored room can link tablets" restore_starts_a_working_room
scenario "the installer opens the firewall for an ordinary user" opens_the_firewall_for_an_ordinary_user
scenario "a second install repairs a half-started room" second_install_repairs_a_half_started_room
scenario "every preflight problem has a next step" every_missing_program_has_a_next_step
scenario "the wall opens in any known browser" the_wall_opens_in_any_known_browser
scenario "the manager page opens beside the wall" the_manager_page_opens_beside_the_wall
scenario "inside Windows, the scripts open Windows" in_windows_the_scripts_open_windows
scenario "a missing browser is said out loud" a_missing_browser_is_said_out_loud
scenario "the hotspot finds the Wi-Fi card" hotspot_finds_the_wifi_card
scenario "the hotspot keeps the old one without a card" hotspot_keeps_the_old_one_without_a_card
scenario "the room check sees every cancel list" room_check_sees_every_cancel_list
scenario "the room check sees the signer and the room card" room_check_sees_the_signer_and_the_room_card
scenario "the room check warns before a tablet stops" room_check_warns_before_a_tablet_stops

if [[ "$failures" -gt 0 ]]; then
  echo "${failures} room script checks failed." >&2
  exit 1
fi
echo "Room script checks passed."
