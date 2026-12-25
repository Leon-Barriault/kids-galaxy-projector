# QR tablet enrollment and two-layer revocation

Status: accepted
Date: 2026-12-25

## Context

Release tablets used to carry a per-tablet PKCS#12 inside the APK. Pairing a
new tablet meant USB, a rebuild, or copying that card. Wave 6 adds a one-time
QR enrollment so a standard APK can join the room without a cable.

The room already terminates mTLS at nginx. The root CA private key stays on
the galaxy computer and must never be mounted into the FastAPI container.

## Decision

1. An enrollment intermediate CA signs new tablet cards. It has `pathlen:0`
   and `EKU=clientAuth` only. nginx already verifies to depth 2.
2. FastAPI never loads `ca.key` or `enrollment-ca.key`. A local Unix-socket
   signer holds the intermediate key and mints certificates.
3. The signer ignores CSR subject, OU, and extensions. It keeps the public
   key after proof-of-possession, then sets `CN=tablet-<uuid4>`, the role
   from the server token, `CA:FALSE`, `digitalSignature`, and `clientAuth`.
4. First contact pins the room CA SHA-256 fingerprint from the QR, then
   checks the chain and hostname or IP SAN. Release builds never use
   trust-all TLS or cleartext HTTP.
5. Enrollment tokens have at least 256 bits of entropy. Only the SHA-256
   hash is stored. A token is burned before signing and stays burned if the
   CSR or the network later fails.
6. Kid tokens last 5 minutes. Manager tokens last 3 minutes. At most 5 kid
   tokens and 1 manager token may be active. nginx rate-limits `/api/enroll`.
7. The first manager tablet is bootstrapped from the room computer with
   `scripts/enroll_tablet.sh --role manager`. The projector role cannot mint
   tokens. `/setup` is loopback-only and never appears on the wall.
8. Revocation has two layers: an immediate serial denylist in `state/`, and
   a CRL refresh plus nginx reload. The last linked manager tablet cannot
   remove itself.
9. Existing per-tablet `.p12` cards keep working. Their serials join the
   same revocable inventory.

## Consequences

QR pairing removes USB for room association. Locked Android kiosk mode still
needs a factory reset and USB through `provision_kid_tablet.sh`.
