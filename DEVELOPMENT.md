# Local Development & Testing (no dedicated hardware required)

Parents, teachers, and daycare staff should use the plain-language guides in
[docs/user/en/](docs/user/en/install.md) or [docs/user/fr/](docs/user/fr/install.md).
This file is for people who change the code.

This project is designed so you can develop and test without dedicated server hardware or a projector.

The backend is platform-neutral and is referred to as the **server side**. The repository path `houston/` is the server-side directory; it does not imply a Raspberry Pi runtime requirement.

## Quick start (Docker)

```bash
# From the repository root
docker compose up --build
```

Field machines can pull the published image:

```bash
docker pull ghcr.io/leon-barriault/kids-galaxy-projector:latest
bash scripts/install_room.sh --pull
```

`:latest` is published from `main`. A room that needs a pinned version can set
`KIDS_GALAXY_IMAGE` to a published `X.Y.Z` image tag, or to a `sha-<commit>`
tag from a `main` push. Git release tags stay `vX.Y.Z`. The GHCR semver tag
drops the leading `v`. A pin must name a tag that has already been published.
If the named image cannot be pulled, `scripts/install_room.sh --pull` falls
back to a local build.

`scripts/install_room.sh --dry-run` checks Docker, Compose, OpenSSL, curl,
disk space, and ports 8000/8443 without writing certificates or starting
containers. The Windows entry point is
`scripts/windows/kids-galaxy-install.ps1`. A second run reuses the room CA
and tablet cards. The installer never prints private keys or the PKCS#12
password.

The secure stack advertises `_kidsgalaxy._tcp` with the hostname
`kids-galaxy.local`. Tablets browse with `NsdManager`,
connect by that name, and keep the last resolved address so `.local` lookup
does not depend on the tablet DNS stack. Hostname verification and CA pinning
stay on. A discovered name that is not a room name is dropped. If discovery
fails, the picker still accepts a typed address.

- API + galaxy page: http://127.0.0.1:8000  
- Health: http://127.0.0.1:8000/health  
- Optional projector mock: `docker compose --profile full up` → http://127.0.0.1:8080

The bench Compose file sets `INSECURE_DEV=1` and publishes port 8000 on
`HOUSTON_BIND` (default `127.0.0.1`). On that path the server creates a
local self-signed CA and server certificate when the cert directory is empty
or the cards are expired, so Manager QR enrollment can be tried without a
pre-provisioned room PKI. Field machines use `docker-compose.secure.yml`,
which keeps FastAPI on loopback and puts tablets on the mTLS gateway.

Point the Android emulator at `http://10.0.2.2:8000/`. That alias maps to
host loopback, so the default compose bind is enough. If the emulator shows
`ERR_ADDRESS_UNREACHABLE`, cold boot it, or use `adb reverse tcp:8000 tcp:8000`
and `http://127.0.0.1:8000/`. A physical debug tablet on Wi-Fi needs
`HOUSTON_BIND=0.0.0.0` and this PC’s LAN address.

To try **Add a tablet** with a real phone on the bench, also set
`ROOM_ADDRESS` to that LAN address, because a container cannot see it, and put
`app-debug.apk` and `manager-debug.apk` in `houston/apps`. The bench shares debug
builds. A real room refuses them.

## Running tests

```bash
cd houston
python -m venv venv
source venv/bin/activate   # or Windows equivalent
pip install -r requirements-dev.txt
pytest tests/ -v --cov=app --cov=main --cov-report=term-missing
```

On Windows, activate the virtual environment with
`.\venv\Scripts\Activate.ps1`, put OpenSSL on `PATH` (Git for Windows is
enough), and run the same pytest command. CI also runs the unit suite on
`windows-latest`. Native Windows support is recorded in
[ADR 0008](docs/decisions/0008-windows-native-server.md). Phase 2 builds
`KidsGalaxyServer-Setup.exe` with
`scripts/windows/kids-galaxy-houston-package.ps1`. Program files go to
`C:\Program Files\Kids Galaxy\Houston\`. Room data stays in
`%ProgramData%\KidsGalaxy\`. The installer ships `openssl.cnf` beside the
bundled OpenSSL, so a clean PC does not need Git. Secret-folder grants use
well-known SIDs, and shipped PowerShell scripts are UTF-8 with BOM, so French
Windows PowerShell 5.1 can lock the cards and show the accents. A later setup
repairs a secret folder left with no usable ACEs. The bilingual `/setup` wizard is the first-run
page of that path. Open `http://127.0.0.1:8000/setup` on the same computer.
Start Menu shortcuts and the tray open the wizard, the wall, and the manager
page, and they start or stop Houston. An upgrade keeps room data and the
mTLS cards. A tagged version has the setup file and
`KidsGalaxyServer-Setup.exe.sha256` on its page, and a merge to `main` publishes its
tested one in the pre-release `windows-installer`. Sign the file only when
`KIDS_GALAXY_SIGN_PFX` is set. The field checklist is in
[docs/windows-native-field-checklist.md](docs/windows-native-field-checklist.md).
The stories live in
[docs/aidlc/intents/261228-windows-server-installer/](docs/aidlc/intents/261228-windows-server-installer/stories.md).
The server folder is `houston/`. The former path was `pi-server/`.

From the repository root, `make verify` runs the normal application gates: lint,
architecture boundaries, English/French catalog parity, the version numbers, both Python
suites, and Android JVM tests.

`make i18n` checks that the kid app, manager app, server catalogs, and projector
page expose the same message keys in English and Canadian French. A missing key,
an extra key, a mismatched placeholder, or French `:`, `?`, or `!` without a
preceding non-breaking space fails that gate. The tablet language toggle is
stored on the device and, on first launch, follows the device locale (`fr` and
`fr-CA` open in French). API calls send that choice as `Accept-Language`. The
shared projector language is still chosen in the manager app so one room keeps
one sky.

The suites are separated by cost and purpose (see [ARCHITECTURE.md](ARCHITECTURE.md)):

| Suite | What it covers |
|-------|----------------|
| `tests/unit/domain/` | Business rules in isolation — no I/O, no framework |
| `tests/unit/application/` | Use-case orchestration, driven entirely by fakes |
| `tests/unit/infrastructure/` | Real disk, real Pillow, injected clock |
| `tests/integration/` | The HTTP contract, end to end |

### Android tests

The domain and presentation layers are plain Kotlin, so they run on the JVM with
no emulator:

```bash
cd android && ./gradlew testDebugUnitTest
```

This covers the texture-projection mathematics, drawing/undo rules, ViewModel
state, and the shared connection module.

### Projector tests

The projector requires a real browser/WebGL runtime. Play every check of the wall
and of its pages locally with:

```bash
make check-projector
```

That takes about ten minutes. Do it before you open a pull request that changes the
wall, and say so in the pull request.

On the pull request itself, Projector CI takes a quick look: the wall starts,
planets arrive and leave, and the setup and manager pages work. The long checks
play at night when something changed, and with **Run workflow** on
*Long wall checks* in GitHub Actions. When a night is red, GitHub opens an issue.

## Architecture boundaries

The layering is enforced, not merely documented:

```bash
make arch
```

It fails the build if the Kotlin domain imports `android`/`androidx`, if either
domain layer reaches outward, if the Python domain imports FastAPI or Pillow, or
if any active projector module references a remote URL that would break offline
operation. Read [ARCHITECTURE.md](ARCHITECTURE.md) before adding a layer.

## Offline assets

The projector is designed to operate on a local network with no internet access,
so Three.js is vendored into `houston/static/vendor/` and served locally. The two
fonts of the wall and of its pages are in `houston/static/fonts/`. To update the pinned
version of Three.js:

```bash
make vendor-three
```

Never reintroduce a CDN `<script>` or `@import` — `make arch` will fail, and the
projector could render a black screen in an offline field deployment.

## Certificate-based authentication (mTLS)

We use **mutual TLS** for field/release tablet traffic. The kid and manager apps
have separate role-specific client identities.

### Generate certificates

```bash
cd houston/certs
chmod +x generate_certs.sh
SERVER_IP=192.168.0.52 ./generate_certs.sh
# SERVER_IP is required. The lab script does not guess 10.42.0.1.
# Optional overrides:
#   SERVER_DNS=kids-galaxy.local
#   CLIENT_P12_PASSWORD=<kid-install-secret>
#   MANAGER_P12_PASSWORD=<manager-install-secret>
#   DAYS=825
# If the password is omitted, a random one is written to p12-password.
```

The generator creates:

- `server.crt` / `server.key` — server-side gateway identity
- `client.crt` / `client.p12` — drawing tablet identity (`OU=kid`)
- `manager.crt` / `manager.p12` — manager identity (`OU=manager`)
- `ca.crt` / `ca.key` — deployment CA

The server certificate carries `subjectAltName` entries for the IP **and** DNS
name. Modern Android/OkHttp validate SANs rather than relying on Common Name.

Verify what you generated:

```bash
openssl verify -CAfile ca.crt server.crt
openssl verify -CAfile ca.crt client.crt
openssl verify -CAfile ca.crt manager.crt
openssl x509 -in server.crt -noout -ext subjectAltName
```

### Run the field gateway with mTLS enforced

The production deployment is intended to sit behind the local mTLS gateway so
verified certificate information can be translated into the trusted role marker
used by the FastAPI auth layer. Do not expose the authority-bearing API directly
on an untrusted event network.

For direct TLS testing, a server can be started with a required client
certificate:

```bash
uvicorn main:app --host 127.0.0.1 --port 8443 \
  --ssl-keyfile certs/server.key \
  --ssl-certfile certs/server.crt \
  --ssl-ca-certs certs/ca.crt \
  --ssl-cert-reqs 2
```

### Give each app its client certificate

A tablet gets its card in one of two ways:

- **By QR code**, the usual way. The app makes a key in the Android Keystore and sends a
  signing request with the scanned code. The signer of the room answers with a card for
  that one tablet. The app is the same for every tablet. See
  [ADR 0005](docs/decisions/0005-qr-tablet-enrollment.md).
- **By cable**, for a kid tablet in lock mode. The card is a file in the assets of the app.
  `scripts/production_certs.sh` makes a **per-tablet** PKCS#12 and puts it there as
  `client.p12` or `manager.p12`. Then the app of that tablet is built:
  `scripts/build_tablets.sh` for the first two, `scripts/provision_kid_tablet.sh` for a later
  kid tablet.

Lab and CI still use the shared role identities from `generate_certs.sh`:

```bash
mkdir -p android/app/src/main/assets android/manager/src/main/assets
cp houston/certs/client.p12 houston/certs/ca.crt \
   android/app/src/main/assets/
cp houston/certs/manager.p12 houston/certs/ca.crt \
   android/manager/src/main/assets/
```

These files are gitignored and must never be committed.

Release builds fail if the server host, certificate password, or
`android/keystore.properties` is missing. Prefer the environment variable so
the password does not appear in the process list:

```bash
cd android
export KIDS_GALAXY_CERT_PASSWORD=<kid-install-secret>
./gradlew :app:assembleRelease -PkidsGalaxyServerHost=192.168.0.52

export KIDS_GALAXY_CERT_PASSWORD=<manager-install-secret>
./gradlew :manager:assembleRelease -PkidsGalaxyServerHost=192.168.0.52
```

### Build the apps that a tablet gets by QR code

GitHub builds and signs these two for every version (`app-files.yml`). They are in the
Windows installer and on the page of the version. You need this only to try a change.

These two hold no card and no password. A tablet asks for its own card when it is
linked. `bash scripts/build_tablets.sh --share` builds them and puts them in
`houston/apps`. In PowerShell:

```powershell
cd android
.\gradlew :app:assembleRelease :manager:assembleRelease "-PkidsGalaxyWithoutCard=true"
Copy-Item app\build\outputs\apk\release\app-release.apk ..\houston\apps
Copy-Item manager\build\outputs\apk\release\manager-release.apk ..\houston\apps
```

The file names do not matter: the server reads what a file holds.
`python3 scripts/check_app_files.py FILE FILE` says what it thinks of them.

### Passwords and defaults

Gradle's `ORG_GRADLE_PROJECT_kidsGalaxyCertPassword` environment variable also
keeps the password off the process list.

`-PkidsGalaxyCertPassword=...` still works. Debug builds keep the emulator
host and lab certificate-password defaults.

Both modules inject `SERVER_BASE_URL`, `USE_MTLS` and the certificate password by
build type. **Debug** builds use cleartext HTTP for lab work and their debug-only
network-security policy permits it. **Release** builds use HTTPS + mTLS and their
main network-security policy rejects cleartext fallback.

The shared `MutualTls` implementation pins trust to the CA of the room and installs the
client identity: the card of the Android Keystore when the tablet was linked with a QR
code, or else the `.p12` of the assets. Without either, setup fails. It never downgrades
silently to unauthenticated transport.

Tablets with a card in their assets keep working. See
[ADR 0003](docs/decisions/0003-tablet-certificate-enrollment.md).

The application-level mTLS boundary is independent of the Wi-Fi or LAN technology.
The system may run on an existing private LAN, dedicated Wi-Fi, or another local
network topology without changing the server-side architecture.

## Production room

Parents and teachers follow
[docs/user/en/production-setup.md](docs/user/en/production-setup.md)
and [docs/user/en/kid-tablet.md](docs/user/en/kid-tablet.md)
(French: `docs/user/fr/`).
Those pages are the operating procedure.

The scripts behind them:

| Script | Role |
| --- | --- |
| `scripts/setup_host.sh` | Install Docker Engine inside Ubuntu, OpenSSL, and adb. On WSL it stops if Docker Desktop is running |
| `scripts/wsl_bringup.sh` | Start Docker and the room after a Windows sign-in |
| `scripts/print_windows_commands.sh` | Print the admin PowerShell lines with this distro name and user filled in |
| `scripts/windows/kids-galaxy-firewall.ps1` | Private-profile firewall rules for 8443 and 5353, limited to the local subnet |
| `scripts/windows/kids-galaxy-portproxy.ps1` | NAT-mode forward of port 8443. The distro name is detected |
| `scripts/windows/kids-galaxy-autostart.ps1` | Sign-in task. Distro and user default to the Windows default distro |
| `scripts/windows/kids-galaxy-hotspot.ps1` | Windows hotspot plan. `-WhatIf` does not start it. No uplink means stop |
| `scripts/production_certs.sh` | Idempotent CA, server renewal, extra server names, per-tablet cards, CRL revoke |
| `scripts/setup_room.sh` | Calls `production_certs.sh init`, starts the signer, then the secure compose stack. Without internet it starts the image that is already there |
| `scripts/install_room.sh` | Preflight, optional GHCR pull, firewall, then `setup_room.sh`. `--dry-run` changes nothing |
| `scripts/windows/kids-galaxy-install.ps1` | Windows/WSL2 entry point for the same installer |
| `scripts/open_manager.sh` | Open the manager page on this computer's own screen, and leave a shortcut. `kids-galaxy-open-manager.ps1` does it on Windows |
| `scripts/reset_manager_pin.sh` | Forget the PIN of the manager page and lock the open ones |
| `scripts/check_manager_page.py` | Drive the manager page in a real browser, in a room with real cards. CI runs it |
| `scripts/check_setup_page.py` | Walk the `/setup` wizard and link the first tablet, in the same room. CI runs it |
| `scripts/capture_manager_pictures.py` | Take the pictures of the Sky tab from the real wall, for the page and the tablet. Run it after a change to the wall |
| `scripts/check_room.sh` | Health, tablet door, QR signer, dates of every card and cancel list, disk, backup presence |
| `scripts/check_room_scripts.sh` | Runs the room scripts against stand-ins for Docker, sudo, and systemd. CI runs it |
| `scripts/backup_room.sh` / `restore_room.sh` | Encrypted safety copy of planets, state, certificates, and the release keystore |
| `scripts/update_room.sh` / `rollback_room.sh` | Retag `kids-galaxy-houston:room` and `:previous` |
| `scripts/create_tablet_keystore.sh` | Room signing key, gitignored |
| `scripts/provision_kid_tablet.sh` | Install, device owner, lock task |
| `scripts/replace_kid_tablet.sh` | Revoke, issue, build, provision, print elapsed seconds |

`houston/certs/generate_certs.sh` remains the lab reset used by CI.
It now also writes an empty `ca.crl` so the gateway can start.
A real room should use `production_certs.sh`, which keeps the CA and can
cancel one tablet. The secure compose file tags the server image
`kids-galaxy-houston:room` and nginx reads `ca.crl`.

Kid-tablet lock mode is device owner plus Lock Task. There is no paid MDM.
`KidTabletPolicy` is the restriction list. USB debugging stays available on
purpose. Boot-on-charge is not an Android API this project can set.

The manager tablet has a button labeled Erase the names, under Before you leave.
It blanks saved planet names and keeps the drawings.
`scripts/clear_planet_names.sh` does the same thing on the computer.
`scripts/backup_room.sh` copies the drawings and leaves those names out.

## Android kiosk / single-app mode

The kid app is intended to be the **only** application on its tablet
(Corporate-Owned Single-Use / COSU style).

### Development / lab (ADB)

```bash
# After factory reset / no Google account
adb install -r app-debug.apk
adb shell dpm set-device-owner com.kidsgalaxy/.DeviceAdminReceiver
```

Then start Lock Task Mode from the app (or set `android:lockTaskMode="if_whitelisted"`).

### Production

Use Android Enterprise (zero-touch or QR enrollment) with a Device Policy Controller that:

- Sets the app as the preferred home / launcher
- Allowlists only this package for Lock Task Mode
- Restricts settings, notifications, and other apps

See `android/.../AndroidManifest.xml` and the Device Admin receiver for the hooks.

## Branching and Definition of Done

The delivery lifecycle is documented in [AI-DLC.md](AI-DLC.md). The branch
and tag rules are documented in [BRANCHING.md](BRANCHING.md).

```text
short branch from main
        │
        ▼
pull request to main
        │
        ▼
      main
        │
        ▼
     vX.Y.Z
```

Work starts on a short branch from `main` and returns through a pull request
to `main`. Léon approves the merge. Release tags are cut on `main`. An urgent
fix uses the same path.

A green `main` means the approved work passes automated gates. A room is
updated to a tag only after the physical checklist in
[docs/release-readiness.md](docs/release-readiness.md).

### Definition of Done

- Every change keeps CI green: lint, architecture, unit, integration, Android,
  security, English and French parity, and applicable projector gates.
- A feature has recorded Gate 1 before Construction, and Gate 2 before merge.
- Short-lived branches are deleted after merge.
- A room update to a tag receives the required server-side, tablet, projector,
  print, and STL validation.
- Versions are tagged on `main` with semantic version tags such as `v1.7.0`. The steps are
  in [BRANCHING.md](BRANCHING.md).
- A red pipeline blocks the merge.
