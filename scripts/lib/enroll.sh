#!/usr/bin/env bash
# Start or refresh the enrollment signer and the files nginx needs.

write_legacy_tablet_manifest() {
  : "${CERT_DIR:=$ROOT/pi-server/certs}"
  : "${STATE_DIR:=$ROOT/pi-server/state}"
  mkdir -p "$STATE_DIR"
  python3 - "$CERT_DIR" "$STATE_DIR" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

cert_dir = Path(sys.argv[1])
state_dir = Path(sys.argv[2])
tablets = []
folder = cert_dir / "tablets"
if folder.is_dir():
    for item in sorted(folder.iterdir()):
        if not item.is_dir() or ".revoked-" in item.name:
            continue
        cert = item / "client.crt"
        role_file = item / "role.txt"
        if not cert.is_file() or not role_file.is_file():
            continue
        serial = (
            subprocess.run(
                ["openssl", "x509", "-in", str(cert), "-noout", "-serial"],
                check=True,
                capture_output=True,
                text=True,
            )
            .stdout.strip()
            .split("=", 1)[-1]
        )
        serial = serial.strip().lstrip("0").upper() or "0"
        tablets.append(
            {
                "name": item.name,
                "role": role_file.read_text(encoding="utf-8").strip(),
                "serial": serial,
            }
        )
path = state_dir / "legacy-tablets.json"
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps({"tablets": tablets}, indent=2) + "\n", encoding="utf-8")
tmp.replace(path)
path.chmod(0o600)
PY
}

signer_answers() {
  python3 "$ROOT/scripts/enroll_signer.py" --socket "$STATE_DIR/enroll-signer.sock" --check \
    2>/dev/null
}

# A process number is reused after a restart, and the file can come from a safety
# copy made on another computer. Only stop a process that really is this signer.
is_room_signer() {
  local pid="$1"
  [[ "$pid" =~ ^[0-9]+$ && -r "/proc/${pid}/cmdline" ]] || return 1
  tr '\0' ' ' <"/proc/${pid}/cmdline" 2>/dev/null \
    | grep -qF -- "enroll_signer.py --socket ${STATE_DIR}/enroll-signer.sock"
}

# Start the signer, or restart it so it runs the current files and socket.
# Sets SIGNER_READY to 1 when it answers. A room without it still shows planets.
ensure_enrollment_runtime() {
  : "${CERT_DIR:=$ROOT/pi-server/certs}"
  : "${STATE_DIR:=$ROOT/pi-server/state}"
  export SIGNER_READY=0
  bash "$ROOT/scripts/production_certs.sh" init
  write_legacy_tablet_manifest
  mkdir -p "$STATE_DIR"
  chmod 770 "$STATE_DIR" || true
  local log_file="$STATE_DIR/enroll-signer.log"
  local pid_file="$STATE_DIR/enroll-signer.pid"
  local units="${SYSTEMD_DIR:-/etc/systemd/system}"
  local use_systemd=0 old_pid="" signer_pid=""
  if command -v systemctl >/dev/null 2>&1 && [[ -d "$units" ]]; then
    if [[ -w "$units" ]] || sudo -n true 2>/dev/null; then
      use_systemd=1
    fi
  fi
  if [[ -f "$pid_file" ]]; then
    old_pid="$(tr -d '[:space:]' <"$pid_file" || true)"
    if is_room_signer "$old_pid"; then
      kill "$old_pid" || true
    fi
    rm -f "$pid_file"
  fi
  if [[ "$use_systemd" -eq 0 ]]; then
    umask 007
    # Its own session, so closing this window does not close the signer.
    setsid nohup python3 "$ROOT/scripts/enroll_signer.py" \
      --socket "$STATE_DIR/enroll-signer.sock" \
      --cert-dir "$CERT_DIR" \
      --state-dir "$STATE_DIR" \
      >>"$log_file" 2>&1 </dev/null &
    signer_pid=$!
    echo "$signer_pid" >"$pid_file"
    chmod 600 "$log_file" "$pid_file" || true
    umask 022
  fi
  if [[ "$use_systemd" -eq 1 ]]; then
    local unit="$units/kids-galaxy-enroll-signer.service"
    sudo tee "$unit" >/dev/null <<EOF
[Unit]
Description=Kids Galaxy enrollment signer
After=network.target

[Service]
Type=simple
WorkingDirectory=${ROOT}
ExecStart=/usr/bin/python3 "${ROOT}/scripts/enroll_signer.py" --socket "${STATE_DIR}/enroll-signer.sock" --cert-dir "${CERT_DIR}" --state-dir "${STATE_DIR}"
Restart=always
RestartSec=2
User=$(id -un)
Group=$(id -gn)
UMask=0007
StandardOutput=append:${STATE_DIR}/enroll-signer.log
StandardError=append:${STATE_DIR}/enroll-signer.log

[Install]
WantedBy=multi-user.target
EOF
    sudo systemctl daemon-reload || true
    sudo systemctl enable kids-galaxy-enroll-signer.service || true
    # "enable --now" leaves a running signer on its old files after an update.
    sudo systemctl restart kids-galaxy-enroll-signer.service || true
  fi
  for _ in $(seq 1 20); do
    if signer_answers; then
      export SIGNER_READY=1
      return 0
    fi
    # It already gave up. Waiting longer will not bring it back.
    if [[ -n "$signer_pid" ]] && ! kill -0 "$signer_pid" 2>/dev/null; then
      break
    fi
    sleep 0.5
  done
  echo "The enrollment signer did not answer. New tablets cannot be linked for now."
}
