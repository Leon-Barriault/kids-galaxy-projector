#!/usr/bin/env bash
# GitHub signs the two tablet apps with the key of the project.
# APP_SIGNING_KEY is one line: the password, a colon, and the key file in base64.
# android/app-key.sha256 names the only certificate that may sign a version:
# a tablet refuses an update that another key signed.
#
#   APP_SIGNING_KEY=... bash scripts/use_app_key.sh            put the key where Gradle looks
#   bash scripts/use_app_key.sh --check APKSIGNER APP...       the built files carry that key

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ANDROID="${KIDS_GALAXY_ANDROID_DIR:-$ROOT/android}"
expected="$(tr -d ' \r\n' <"$ANDROID/app-key.sha256")"

die() {
  echo "$1" >&2
  exit 1
}

if [[ "${1:-}" == "--check" ]]; then
  apksigner="$2"
  shift 2
  for app in "$@"; do
    signer="$("$apksigner" verify --print-certs "$app")" || die "$(basename "$app") has no valid signature."
    grep -qi "SHA-256 digest: ${expected}" <<<"$signer" \
      || die "$(basename "$app") is not signed with the key of the project."
    echo "$(basename "$app") is signed with the key of the project."
  done
  exit 0
fi

value="$(printf '%s' "${APP_SIGNING_KEY:-}" | tr -d ' \r\n')"
[[ "$value" == *:* ]] || die "The secret APP_SIGNING_KEY is missing. See BRANCHING.md, The key of the apps."

export STORE_PASSWORD="${value%%:*}"
[[ -z "${GITHUB_ACTIONS:-}" ]] || echo "::add-mask::${STORE_PASSWORD}"
umask 077
keystore="$ANDROID/release.keystore"
printf '%s' "${value#*:}" | base64 -d >"$keystore" || die "APP_SIGNING_KEY was not copied whole."

alias="$(LC_ALL=C keytool -list -v -keystore "$keystore" -storepass:env STORE_PASSWORD 2>/dev/null \
  | sed -n 's/^Alias name: //p' | head -n1)"
[[ -n "$alias" ]] || die "APP_SIGNING_KEY does not open. Copy the whole line again."
actual="$(keytool -exportcert -alias "$alias" -keystore "$keystore" -storepass:env STORE_PASSWORD 2>/dev/null \
  | sha256sum | cut -d ' ' -f 1)"
[[ "$actual" == "$expected" ]] || die "This is another key than the one in android/app-key.sha256."

cat >"$ANDROID/keystore.properties" <<END
storeFile=release.keystore
storePassword=${STORE_PASSWORD}
keyAlias=${alias}
keyPassword=${STORE_PASSWORD}
END
echo "The key of the project is in place."
