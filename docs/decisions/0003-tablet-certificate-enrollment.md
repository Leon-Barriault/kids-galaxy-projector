# Tablet certificate enrollment

Status: accepted. The later path below exists since 2026-12-25: see
[ADR 0005](0005-qr-tablet-enrollment.md). Tablets with a card in their app keep working.
Date: 2026-12-22.

## Context

Kid and manager tablets authenticate to the room gateway with mTLS. Today each
release APK embeds a PKCS#12 and the project CA in application assets.
`MutualTls` opens those assets with a password compiled into `BuildConfig`.
Production rooms already issue a distinct card per tablet
(`scripts/production_certs.sh`) and rebuild that tablet's APK when the card
changes (`scripts/provision_kid_tablet.sh`).

Embedding the identity is operationally simple and matches the current
provisioning scripts. It also means the private key and its password travel
inside the APK, and replacing a tablet requires a rebuild.

## Decision

1. Per-tablet certificate provisioning is the default production path. Shared
   `client.p12` / `manager.p12` files from `generate_certs.sh` remain the lab
   and CI identities.
2. Existing tablet provisioning stays on embedded `.p12` assets. This decision
   does not change `MutualTls`, asset names, or the current rebuild scripts.
3. Release builds must be given the room host, the PKCS#12 password, and
   `android/keystore.properties`. They no longer fall back to the lab password
   `KidsGalaxy`, the hotspot address `10.42.0.1`, or an unsigned APK.
4. The PKCS#12 password may be supplied as the environment variable
   `KIDS_GALAXY_CERT_PASSWORD` so it does not have to appear in `-P` arguments.

## Roadmap and boundary

A later enrollment path may use Device Owner APIs to install the tablet
identity into the Android Keystore, so the private key never sits in APK
assets and a replacement need not rebuild the app.

That work is out of scope until it can:

- keep loading the current asset identity, so already provisioned tablets
  continue to connect;
- leave debug / emulator HTTP builds unchanged;
- preserve the manager-versus-kid role split enforced by the gateway;
- fail closed when neither a Keystore identity nor a valid asset identity is
  present.

Until that enrollment path ships and field tablets have been moved onto it,
asset-based provisioning remains supported.
