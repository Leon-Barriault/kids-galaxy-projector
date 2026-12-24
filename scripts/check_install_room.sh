#!/usr/bin/env bash
# Prove the installer preflight and dry run without talking to a real daemon.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=SCRIPTDIR/lib/install_preflight.sh
source "$ROOT/scripts/lib/install_preflight.sh"

fail() {
  echo "FAIL: $1" >&2
  exit 1
}

kg_is_linux || fail "this check is meant to run on Linux"

free="$(kg_disk_free_mb "$ROOT")"
[[ -n "$free" ]] || fail "disk space was not measured"
[[ "$free" -gt 0 ]] || fail "disk space should be positive"

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT
cat >"$tmpdir/docker" <<'EOF'
#!/usr/bin/env bash
if [[ "${1:-}" == "info" ]]; then
  exit 0
fi
if [[ "${1:-}" == "compose" && "${2:-}" == "version" ]]; then
  echo "Docker Compose version v2"
  exit 0
fi
exit 0
EOF
chmod +x "$tmpdir/docker"
printf '#!/usr/bin/env bash\nexit 0\n' >"$tmpdir/openssl"
printf '#!/usr/bin/env bash\nexit 0\n' >"$tmpdir/curl"
chmod +x "$tmpdir/openssl" "$tmpdir/curl"

export PATH="$tmpdir:$PATH"

report="$(kg_preflight_report "$ROOT")"
if grep -q 'Docker is missing' <<<"$report"; then
  fail "mocked docker should satisfy the docker check"
fi
if grep -q 'OpenSSL is missing' <<<"$report"; then
  fail "mocked openssl should satisfy the openssl check"
fi

INSTALL_MIN_DISK_MB=99999999
report="$(INSTALL_MIN_DISK_MB=99999999 kg_preflight_report "$ROOT")"
grep -q 'Need at least' <<<"$report" || fail "a huge disk requirement should fail preflight"

dry_out="$tmpdir/dry-run.txt"
if ! bash "$ROOT/scripts/install_room.sh" --dry-run --skip-firewall >"$dry_out" 2>&1; then
  cat "$dry_out" >&2
  fail "dry run should succeed when the mocked tools are present"
fi
grep -q 'Dry run finished' "$dry_out" || fail "dry run did not say it finished"
if grep -Eiq 'BEGIN (RSA |OPENSSH |PRIVATE)|p12-password|CLIENT_P12_PASSWORD=' "$dry_out"; then
  fail "installer output leaked a secret"
fi
if grep -q 'The galaxy computer is running' "$dry_out"; then
  fail "dry run started the room"
fi

echo "Installer preflight checks passed."
