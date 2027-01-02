# Kids Galaxy Projector 🌍🚀

A complete, kid-friendly system where children draw a planet on an Android tablet and watch it appear live in a projected high-fidelity 3D galaxy rendered by a laptop or desktop connected to a projector.

**Français (Canada)** : [README.fr.md](README.fr.md)

![The wall in four pictures: the planets round the sun, one planet from close by with a satellite and an astronaut, Halloween, and Christmas](docs/user/images/wall.jpg)

## Download

### [⬇ KidsGalaxyServer-Setup.exe](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe)

Everything the room computer needs, on Windows 10 or 11. No Docker, no Ubuntu.

- This is the newest version. [Its page](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest) says what is new. The [checksum](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe.sha256) is there too.
- The file is not signed. When Windows says that it protected your PC, choose **More info**, then **Run anyway**.
- [A Windows room without Ubuntu](docs/user/en/windows.md) has every step, for the person who prepares the room.
- To try what comes next, take the [newest build of `main`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/download/windows-installer/KidsGalaxyServer-Setup.exe). GitHub tests it on Windows, but no room has tried it.

## Start here

**Parents, teachers, and daycare staff start here.** These pages use short steps and plain words. Programmer notes stay in this file and in [DEVELOPMENT.md](DEVELOPMENT.md).

- [Install the room](docs/user/en/install.md)
- [Production setup](docs/user/en/production-setup.md)
- [A Windows room without Ubuntu](docs/user/en/windows.md)
- [The kid tablet](docs/user/en/kid-tablet.md)
- [Each day](docs/user/en/daily.md)
- [When something goes wrong](docs/user/en/troubleshooting.md)
- [Day-of card](docs/user/en/quick-start.md) ([PDF](docs/user/en/quick-start.pdf))

[CHANGELOG.md](CHANGELOG.md) says what is new in each version.

**Target age**: 4–10 years  
**Hardware**: Android tablet (kiosk / single-app) or Android phone (Android 8+, normal app) + modern laptop/desktop GPU + HDMI/DisplayPort projector  
**Network**: Local only  
**Auth**: Certificate-based (mTLS) – no password, no user, no token at runtime

The server side is platform-neutral, and the projector renderer is designed for a modern laptop/desktop GPU so it can use denser geometry, native high-resolution rendering, real-time shadows, richer seasonal objects and more complex planet features. The server side lives in `houston/`. That directory name does not define the deployment platform.

**Repository**: https://github.com/Leon-Barriault/kids-galaxy-projector

---

## Getting the code (for programmers)

### Option A — Clone with Git (recommended)

```bash
git clone https://github.com/Leon-Barriault/kids-galaxy-projector.git
cd kids-galaxy-projector
```

### Option B — Download ZIP (no Git required)

1. Open the repository: [https://github.com/Leon-Barriault/kids-galaxy-projector](https://github.com/Leon-Barriault/kids-galaxy-projector)
2. Click the green **Code** button
3. Choose **Download ZIP**
4. Unzip the archive on your machine

You will then have the full project tree (`android/`, `houston/`, `docker-compose.yml`, scripts, docs, etc.).

---

## Highlights (production-oriented, AI-DLC)

| Concern | Approach |
|---------|----------|
| High-fidelity projector runtime | Laptop/desktop GPU profile, native 1440p and up to 4K internal rendering |
| Local development without projector hardware | Docker Compose (`docker compose up --build`) |
| First-time room setup | `bash scripts/install_room.sh` (Windows native: `KidsGalaxyServer-Setup.exe`; WSL: `scripts/windows/kids-galaxy-install.ps1`) |
| Tablets find the room after a router address change | The mDNS name `kids-galaxy.local` |
| A new tablet without a cable | Two QR codes, for the Wi-Fi and the app. Then the tablet finds the room, and an adult compares a number |
| Offline operation | Three.js is vendored locally — the projector needs no internet |
| Live updates | Server-Sent Events push each planet instantly (polling fallback) |
| Certificate authentication | Mutual TLS, wired on both server side **and** tablet |
| Manager tools without a tablet | A page on the room computer, `http://127.0.0.1:8000/manager`, behind a PIN |
| Android as the only tablet app | Lock Task Mode + Device Owner / COSU support |
| Architecture | Clean architecture on both sides; boundaries enforced in CI |
| Projector visual QA | Real Chromium/WebGL smoke tests exercise geometry, themes, SSE and scene behavior |
| Room controls | The manager tablet and page choose the sky, calm the wall, hide its words, and check the room health |
| Holidays | Twelve skies for special days, a calendar for each province, and **Today only** for a birthday |
| AI-DLC | Short branch from `main`, pull request to `main`, merge after green CI and Léon's approval |

See **[ARCHITECTURE.md](ARCHITECTURE.md)** for the layering and testing strategy,
**[DEVELOPMENT.md](DEVELOPMENT.md)** for local testing, certificates, kiosk setup,
and the project Definition of Done, **[AI-DLC.md](AI-DLC.md)** for the delivery
lifecycle, and **[BRANCHING.md](BRANCHING.md)** for the branching and release
lifecycle.

---

## Project Structure

```
kids-galaxy-projector/
├── android/                     # Native Android apps (Kotlin + Compose, kiosk-ready)
│   ├── gradlew                  # Gradle wrapper (reproducible builds)
│   ├── gradle/libs.versions.toml  # Shared Android dependency versions
│   ├── connection/              # Shared discovery, mTLS, HTTP, galaxy picker
│   ├── look/                    # Shared colours, letters, sky and buttons
│   ├── manager/                 # Volunteer manager app + JVM unit tests
│   └── app/src/
│       ├── main/kotlin/com/kidsgalaxy/
│       │   ├── domain/          # Rules + entities (no Android imports)
│       │   ├── data/            # Retrofit, mTLS, Bitmap rendering
│       │   ├── presentation/    # ViewModel + UI state
│       │   ├── ui/              # Compose screens
│       │   └── di/              # Composition root
│       └── test/                # JVM unit tests (no emulator needed)
├── houston/                     # Platform-neutral server side + Three.js galaxy
│   ├── main.py                  # ASGI entry point (app = create_app())
│   ├── app/
│   │   ├── domain/              # Rules + entities (no FastAPI imports)
│   │   ├── application/         # Use cases
│   │   ├── ports.py             # Abstractions the use cases depend on
│   │   ├── infrastructure/      # Filesystem, Pillow, pub/sub, rate limiting
│   │   ├── api/                 # Routing + error translation
│   │   └── factory.py           # Composition root
│   ├── tests/                   # unit/{domain,application,infrastructure} + integration
│   ├── certs/                   # mTLS certificate generation (with SANs)
│   ├── static/                  # Galaxy page + vendored Three.js (offline)
│   └── uploads/
├── scripts/                     # Projector/browser and network helpers
├── docker-compose.yml           # Full local stack
├── Makefile                     # make verify runs everything CI runs
├── .github/workflows/ci.yml     # CI: lint, architecture, tests, Android, Docker
├── ARCHITECTURE.md              # Layering + testing strategy
├── AI-DLC.md                    # Inception, Construction, Operations
├── BRANCHING.md                 # Trunk-based flow on main
├── CHANGELOG.md                 # Release notes for tagged versions
├── UNRELEASED.md                # Changelog staging (keep-a-changelog style)
└── DEVELOPMENT.md               # Local workflow and Definition of Done
```

---

## 1. Local development

```bash
docker compose up --build
# → http://localhost:8000
```

The bench stack publishes port 8000 on this computer only
(`127.0.0.1:8000`). The Android emulator reaches that loopback at
`10.0.2.2:8000`.

If the emulator cannot reach the server (`ERR_ADDRESS_UNREACHABLE`, or the
manager says the system could not be reached):

1. Point the debug app at `10.0.2.2:8000`.
2. Cold boot the emulator (Device Manager → Cold Boot Now).
3. Or run `adb reverse tcp:8000 tcp:8000` and use `127.0.0.1:8000`.

A real tablet on Wi-Fi cannot use loopback. Publish the bench on the LAN:

```bash
# Linux, macOS, or Git Bash
HOUSTON_BIND=0.0.0.0 docker compose up --build
```

```powershell
# Windows PowerShell
$env:HOUSTON_BIND="0.0.0.0"
docker compose up --build
```

Then `docker compose ps` should show `0.0.0.0:8000->8000/tcp`. Allow Docker
through the firewall on the private network, and enter this PC’s LAN address
on the tablet, for example `192.168.0.18:8000`. A field room still uses the
secure gateway on port `8443`.

A field computer can pull the published image instead of building:

```bash
docker pull ghcr.io/leon-barriault/kids-galaxy-projector:latest
```

Run tests:

```bash
make install-dev
make test-unit          # domain / application / infrastructure (fast)
make test-integration   # end-to-end through the HTTP API
make test-android       # Kotlin JVM tests (no emulator required)
make verify             # everything CI runs: lint + architecture + all tests
```

---

## 2. Laptop / desktop field deployment

The runtime machine should be a modern laptop or desktop with hardware-accelerated WebGL. A discrete GPU is welcome but not mandatory for modest projector resolutions; the renderer can use native 1440p and scales up to a 3840×2160 internal buffer with device pixel ratio up to 2.

### Network

Connect the server/projector machine and the Android tablets to the same private LAN/Wi-Fi. The application remains local-only and does not require internet access. A dedicated hotspot can still be used when useful, but the network topology is not tied to a particular server platform.

### Server side

First-time room setup:

```bash
bash scripts/install_room.sh --dry-run
bash scripts/install_room.sh --pull
```

On Windows, from the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1 -DryRun
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1 -Pull
```

The installer checks Docker, disk, and ports, reuses existing certificates, and starts the secure stack. Tablets look for `kids-galaxy.local`. If that name does not match the room certificate, the tablet refuses the connection and a volunteer can still type the address.

```bash
cd houston
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
# Bench / development, cleartext, no role checks:
INSECURE_DEV=1 uvicorn main:app --host 127.0.0.1 --port 8000
```

### Native Windows installer

A Windows room PC can run Kids Galaxy Houston without Docker Desktop or WSL2. [Download `KidsGalaxyServer-Setup.exe`](#download), or build it, then run it as administrator. [A Windows room without Ubuntu](docs/user/en/windows.md) has every step, for the person who prepares the room.

The installer places program files in `C:\Program Files\Kids Galaxy\Houston\`. Uploads, state, certificates, and logs stay in `%ProgramData%\KidsGalaxy\`. A Windows service starts Houston after reboot. FastAPI listens on `127.0.0.1:8000`. Tablets use the mTLS door on port 8443. The firewall rule opens that door, and discovery on port 5353, for the Private profile only. Uninstall stops the services and removes those rules. It asks whether to erase the room data too, and keeps it by default. A silent uninstall erases it only with `/ERASEROOM=yes`.

After setup, open `http://127.0.0.1:8000/setup` on that same computer. The bilingual wizard asks for the name, the time zone and the province of the room, checks the network, then helps join the manager tablet and the kid tablets. The page answers only on the computer itself. Start Menu shortcuts and the tray open the wizard, the projector wall, and the manager page. The same controls start and stop Houston, and the tray says when it is ready or stopped. The wall opens on the projector when Windows extends the desktop to it. A later install replaces every program file and keeps the room data and the mTLS cards in `%ProgramData%\KidsGalaxy\`. Houston carries its own OpenSSL configuration, so a clean PC does not need Git or another OpenSSL install. Setup locks the room cards by SID, so French Windows does not need the English group names. If a previous setup left the certs folder locked, the next run opens it again. The tray starts with no console window, including on Windows 11 where Windows Terminal is the default host. If setup fails, it stops and says why, for example which program already uses port 8000. The details are in `%ProgramData%\KidsGalaxy\logs\install.log`. Run the same setup file again after a partial failure. The French shortcut text keeps its accents.

To build the installer on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-houston-package.ps1 -WhatIf
powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-houston-package.ps1
```

The package script checks pinned SHA-256 hashes for embedded Python and WinSW, then compiles the Inno Setup file. It writes `KidsGalaxyServer-Setup.exe.sha256` beside the setup file. A tagged version has both files on its page. The build is unsigned unless `KIDS_GALAXY_SIGN_PFX` points at a code-signing certificate. Windows SmartScreen may warn on an unsigned file. Choose More info, then Run anyway, only when the checksum matches. See [ADR 0008](docs/decisions/0008-windows-native-server.md).

### Native Windows bench

Developers can still run Houston from a virtual environment. This bench path is for code work. It does not replace the installer or the mTLS gateway.

```powershell
cd houston
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:INSECURE_DEV="1"
uvicorn main:app --host 127.0.0.1 --port 8000
```

OpenSSL must be on `PATH`. Git for Windows provides it. The wizard also asks which Wi-Fi the tablets use. Certificate checks stay on with either answer.

Field deployments use the local nginx mTLS gateway in
[docker-compose.secure.yml](docker-compose.secure.yml). The gateway verifies the
client certificate, derives `kid` or `manager` from the certificate OU, and
forwards that role to FastAPI on loopback. Starting uvicorn itself with TLS on
a public interface does not apply those role checks. See
[DEVELOPMENT.md](DEVELOPMENT.md).

### Projector browser

Open the projector URL full-screen in Chromium/Chrome on the laptop. The renderer uses the `laptop-high` quality profile with high-density planet geometry, soft real-time shadows, denser star fields and richer themed scene objects.

The existing `scripts/start_kiosk.sh` helper can still be used on compatible Linux laptop deployments.

---

## 3. Certificate authentication (mTLS)

Every tablet has an ID card of its own, a certificate that its room signed. The tablet and
the room check each other. No password and no user name travels while children draw.

- **By QR code.** The tablet makes its own key, and the room signs a card for it. The code
  works once. One app fits every tablet, so a new tablet needs no new build. See
  [ADR 0005](docs/decisions/0005-qr-tablet-enrollment.md).
- **By cable**, for a kid tablet in lock mode. `scripts/production_certs.sh` makes a card for
  that tablet, and `scripts/provision_kid_tablet.sh` builds it into the app.

The lab and CI share one card for each role:

```bash
# The server IP must be baked into the certificate: Android ignores the
# Common Name and requires a subjectAltName.
(cd houston/certs && SERVER_IP=<SERVER_LAN_IP> ./generate_certs.sh)
cp houston/certs/client.p12 houston/certs/ca.crt \
   android/app/src/main/assets/
cd android
export KIDS_GALAXY_CERT_PASSWORD=<install-time password>
./gradlew assembleRelease -PkidsGalaxyServerHost=<SERVER_LAN_IP>
```

Release builds also need `android/keystore.properties`. They stop when the address, the
password or the signing key is missing.

Full details in [DEVELOPMENT.md](DEVELOPMENT.md).

---

## 4. Android app (core / kiosk)

1. Open `android/` in Android Studio.
2. Build and install.
3. For single-app mode (Device Owner):

```bash
adb shell dpm set-device-owner com.kidsgalaxy/.DeviceAdminReceiver
```

The app is designed to be the only foreground experience on the tablet (HOME category + lockTaskMode).

---

## 5. Security

- Authorization is on by default. Bench work opts out with `INSECURE_DEV=1`
- Cross-origin reads are denied unless `ALLOWED_ORIGINS` is set explicitly
- Upload size rejected **before** the body is buffered (Content-Length + bounded read)
- Magic-byte validation, then re-encoding with Pillow (drops smuggled metadata)
- Filename sanitization + UUID storage; display name kept in sidecar metadata
- Path-traversal protection (basename + containment check)
- `/uploads` files require the projector or manager role
- Logs record planet IDs, not child-typed names
- Per-client rate limiting with bounded memory
- mTLS – certificate-based tablet authentication, implemented on both ends, with
  IP/DNS SANs so Android actually accepts the chain
- Release builds reject cleartext. Debug builds permit it for bench and LAN work
- Release Gradle builds fail if the server host, certificate password, or
  signing keystore is missing
- Request logging disabled in release builds
- Local network only by design
- The manager page answers only on the room computer. A PIN gives that page, and
  no other, the manager role ([ADR 0006](docs/decisions/0006-manager-page.md))
- Print and STL export routes require the manager role in secure deployments.
  App separation alone is not the boundary. Delete and clear-all stay protected
  by the manager role when authorization is on

---

## 6. Projector visual profile

The wall is drawn for the graphics card of a laptop or a desktop (`laptop-high`):

- up to 3840×2160 pixels inside, with a device pixel ratio up to 2
- fewer pixels, step by step, on a computer that cannot keep up. The words stay sharp
- a light body for every planet in the wide view, and the full one with raised paint when
  the camera comes near
- the sun lights every planet, with soft shadows in real time
- a painted sky and a living sun, and for each holiday its own colours, weather and visitors

The drawing of the child always stays recognizable. The wall should look like a galaxy of
carefully made toys in real light, rather than like an exact model of space.

---

## 7. CI / Quality gates

Every push and pull request to `main` runs the applicable gates:

- **Lint** – Python (ruff), Dockerfile (hadolint), shell (shellcheck), Kotlin (ktlint, whole tree)
- **Architecture** – domain layers must stay framework-free, dependencies must
  point inwards, and `static/` must not reference the public internet
- **Unit tests** – domain, application (with fakes), infrastructure
- **Integration tests** – end-to-end through the HTTP API
- **Projector WebGL** – a real Chromium takes a quick look: the wall starts, planets arrive
  and leave, and the setup and manager pages work. The long checks of every shape, theme,
  visit and picture play at night and before a version
  ([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md))
- **Certificates** – the generated chain must validate and carry an IP SAN
- **Android** – the apps compile, their JVM unit tests run, Android lint runs,
  and release APKs assemble with R8 using ephemeral CI signing
- **Dependency audit** – pinned Python packages are checked with pip-audit
- **Docker** – image builds, health check passes, vendored Three.js is served
- **Windows installer** – `KidsGalaxyServer-Setup.exe` builds on `windows-latest`, answers `/health`, keeps `/setup` on loopback, survives an upgrade, and recovers the Houston service
- **Published image**: pushes to `main` publish `ghcr.io/leon-barriault/kids-galaxy-projector`, including `latest`. Pull requests do not publish.
- **Version numbers** – the apps, the server and the Windows setup carry the number of the newest version
- **Windows installer download**: a `vX.Y.Z` tag publishes `KidsGalaxyServer-Setup.exe` and its SHA-256 checksum on the page of the version, where the [download](#download) points. A merge to `main` publishes its tested installer in the pre-release `windows-installer`. Pull requests do not publish.

A red pipeline blocks the merge.

---

## 8. Branching and releases

The project uses AI-DLC and a trunk-based flow on `main`:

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

- Work starts on a short branch from `main` and returns through a pull request to `main`.
- Léon approves the merge after green CI and review.
- `main` is field-ready production code and is tagged for releases.
- An urgent fix uses the same short-branch path to `main`.
- Short-lived branches are deleted after merge.

See [AI-DLC.md](AI-DLC.md) for the lifecycle. [BRANCHING.md](BRANCHING.md) has the complete workflow, and the steps of a new version.

---

## Community

- [Contributing](CONTRIBUTING.md): local setup, branches, tests, and pull requests
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md): report a vulnerability in private

---

## License

Kids Galaxy Projector uses a **source-available dual-licensing model**.

| Use | License |
|-----|---------|
| Personal / hobby use | Permitted under the [Non-Commercial Source License](LICENSE) |
| Education and non-commercial research | Permitted under the [Non-Commercial Source License](LICENSE) |
| Business evaluation / proof of concept | Permitted if it is not production use or part of a paid service |
| Production use inside a business | **Commercial license required** |
| Paid product, installation, event, or service | **Commercial license required** |
| SaaS / hosted commercial service | **Commercial license required** |
| OEM integration, redistribution, resale, or rebranding | **Commercial license required** |

The public license is source-available rather than OSI-approved open source because it
restricts commercial use. See [LICENSE](LICENSE) for the public license terms and
[COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) for commercial licensing information.

Versions previously distributed under the MIT License remain subject to the MIT terms
under which those copies were received; the new license does not retroactively revoke
those previously granted permissions.
