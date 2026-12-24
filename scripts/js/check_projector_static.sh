#!/usr/bin/env bash
#
# Fast, offline-friendly projector static checks.
#
# TypeScript is a CI/dev tool only. The wall never loads it, and this script
# does not fetch anything at runtime: the caller supplies a tsc binary.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
tsc_bin="${TSC_BIN:-tsc}"

if grep -nE 'PlanetEntity\.prototype\.[A-Za-z0-9_]+[[:space:]]*=' \
    "${repo_root}/pi-server/static/galaxy.js" \
    "${repo_root}/pi-server/static/projector/"*.js; then
  echo "PlanetEntity.prototype assignments are no longer allowed." >&2
  exit 1
fi

if grep -n 'detailedAstronaut' \
    "${repo_root}/pi-server/static/galaxy.js" \
    "${repo_root}/pi-server/static/projector/"*.js; then
  echo "Dead detailedAstronaut code is still present." >&2
  exit 1
fi

command -v "${tsc_bin}" >/dev/null || {
  echo "tsc required (set TSC_BIN to the TypeScript compiler)" >&2
  exit 1
}

"${tsc_bin}" -p "${repo_root}/pi-server/static/jsconfig.json" --pretty false
echo "Projector static checks passed."
