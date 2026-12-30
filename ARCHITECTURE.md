# Architecture

The server-side and Android applications follow clean-architecture layering: dependencies
point inwards, and the innermost layer knows nothing about frameworks. The projector
is a browser runtime with a different shape, but its composition rules and offline
boundary are also explicit and enforced.

The backend is platform-neutral. Documentation refers to it as the **server side**,
**server-side application**, or **server**. The repository path `houston/` is the
server-side directory and does not imply a Raspberry Pi deployment. The former
path was `pi-server/`. Native Windows support is recorded in
[ADR 0008](docs/decisions/0008-windows-native-server.md): POSIX keeps `flock`,
`umask(0o077)`, and atomic replace; Windows uses matching lock and permission
helpers in `app/infrastructure/os_compat.py`. The native installer places
program files in `C:\Program Files\Kids Galaxy\Houston\` and room data in
`%ProgramData%\KidsGalaxy\`. Houston stays on loopback. Tablets use the
Windows nginx mTLS door on port 8443. The first-run wizard lives on the
loopback page `/setup`. Its rules are in `app/domain/setup_wizard.py`, the use
case is `app/application/setup_wizard.py`, and the LAN, firewall, and saved
choices adapters are in infrastructure. `/setup` and `/api/setup/wizard` stay
on the computer itself. Start Menu shortcuts and a tray icon open that page,
the wall, and the manager page. An optional WebView2 window hosts the same
loopback wizard. Secret folders under ProgramData stay with SYSTEM and
Administrators. An upgrade keeps those folders.

```
        ┌──────────────────────────────────────────┐
        │  api / ui          (FastAPI, Compose)    │  ← transport, rendering
        ├──────────────────────────────────────────┤
        │  application       (use cases)           │  ← orchestration
        ├──────────────────────────────────────────┤
        │  domain            (rules, entities)     │  ← no framework imports
        └──────────────────────────────────────────┘
                     ▲
        ┌────────────┴─────────────────────────────┐
        │  infrastructure / data  (adapters)       │  implements the ports
        └──────────────────────────────────────────┘
```

The rule that makes this real: **the domain imports nothing outward.** It is
enforced in CI (`architecture` job) and locally with `make arch`, so the
boundary cannot erode quietly.

## Server side (`houston/`)

| Path | Responsibility | May import |
|------|----------------|------------|
| `app/domain/` | Planet entity, naming rules, image acceptance rules, error types. `holidays.py` knows when each holiday has the wall, `behavior.py` decides which sky it shows | stdlib only |
| `app/application/` | Use cases for submit/read/delete/export orchestration | domain, ports |
| `app/ports.py` | Abstract repositories, publishers, rate limiting, image/export services | domain |
| `app/infrastructure/` | Filesystem storage, Pillow processing/export, in-memory pub/sub and rate limiting, OS helpers | domain, ports, libraries |
| `app/api/` | FastAPI routing; maps domain errors to HTTP status codes | everything inward |
| `app/factory.py` | Composition root: chooses adapters and wires them together | everything |
| `main.py` | ASGI entry point (`app = create_app()`) | factory |

Why it is shaped this way:

- **The domain is framework-free**, so the rules that matter are tested without
  HTTP, disk, or Pillow.
- **Use cases depend on ports, not adapters.** Application behavior is tested
  against fakes, including ordering guarantees.
- **The API layer is thin.** It reads the request, calls a use case, and
  translates domain/application outcomes into HTTP responses.

### Request flow for an upload

```
POST /api/upload
  → api/routes         size guard, read bounded body
  → SubmitPlanetUseCase
      rate_limiter.check()          (cheapest rejection first)
      domain rules                  content type, magic bytes, size
      image_processor               re-encode → strips hostile metadata
      repository.save()             image + sidecar JSON
      repository.prune()            bound disk usage
      publisher.publish()           push to connected projectors
  → 200 with the planet payload
```

### A new tablet gets its app

`AppSharing` opens at most one link for each app and keeps it in memory. It asks the
`AppShelf` for the files in the apps folder, which `app_file_reader.py` describes from
their own content: package, version, signature, and whether an ID card is inside. The
two pages of the room computer and the manager app open a link through the same routes.

A phone without a card reaches `get_app_routes.py` and nothing else. It arrives over a
plain link at port 8443, where nginx answers only `/get/<code>`. See
[ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md). The app then finds the room and asks to
join: an adult compares a number on both screens
([ADR 0010](docs/decisions/0010-join-with-a-number.md)).

## Android drawing app (`android/app/src/main/kotlin/com/kidsgalaxy/`)

| Path | Responsibility | May import |
|------|----------------|------------|
| `domain/model/` | `Drawing`, `StrokePath`, `Point`, `CanvasSize`, planet design choices | Kotlin stdlib only |
| `domain/render/TextureProjection.kt` | Canvas → texture coordinate mathematics | Kotlin stdlib only |
| `domain/repository/`, `domain/render/PlanetTextureRenderer.kt` | Ports | domain |
| `domain/usecase/` | Send-planet orchestration | domain |
| `data/remote/` | Retrofit API + mTLS-capable OkHttp client | domain, libraries |
| `data/render/` | Android texture renderer | domain, Android |
| `data/repository/` | Retrofit repository adapter | domain, libraries |
| `presentation/` | ViewModel and UI state | domain |
| `ui/` | Compose screens and Android-facing value conversion | presentation, domain |
| `di/ServiceLocator.kt` | Composition root | everything |

Two deliberate choices:

- **The domain uses `Point` and an ARGB `Int`** rather than Compose's `Offset`
  and `Color`, keeping it independent of the UI toolkit.
- **The ViewModel receives use cases** rather than building transport objects,
  so its state machine is testable without Android networking.

A hand-rolled `ServiceLocator` is used rather than Hilt because the graph is
small and explicit.

## Manager and shared modules

`android/manager` is a separate authority-bearing application. It owns the
volunteer/admin UI and the planet-management API adapter; it does not share UI
or application state with the kid app. `android/connection` contains connection
and certificate plumbing that is shared where appropriate. `android/look` holds
the colours, letters, sky and buttons of the wall. It knows nothing about planets
or the network.

The manager app shows the words and the pictures of the manager page on the room
computer. It has no Refresh button: while someone can see it, `MainActivity` looks at
the room every few seconds, and both view models leave out an answer that is older than
a press on the tablet. `PlanetPictures` loads the wall's photo of every planet once. As
long as the server answers with a stand-in, it asks again, less and less often.

Transport policy is build-type specific:

- **Debug manager builds** may use cleartext HTTP for bench development.
- **Release manager builds** use HTTPS and present the role-specific
  `manager.p12` identity through `MutualTls`.
- Release network security does not permit cleartext fallback. A broken secure
  configuration must fail rather than silently downgrade administration calls.

The TLS gateway derives the manager role from the verified client certificate;
request headers alone cannot promote a client into that role.

## Projector runtime (`houston/static/`)

The projector is a first-class subsystem rather than an incidental static page.
It is intentionally offline and is exercised in a real Chromium/WebGL runtime
by Projector CI.

| Path | Responsibility |
|------|----------------|
| `galaxy.js` | Browser composition root and render loop |
| `projector/PlanetRenderPipeline.js` | Validates and installs the named, ordered planet-render stages |
| `projector/PlanetEntity.js` | Planet object/lifecycle surface extended by rendering stages |
| `projector/GalaxyScene.js`, `GalaxyEnvironment.js` | Scene, lighting, background/environment composition |
| `projector/SkyBackdrop.js`, `LivingSun.js`, `PaintedOnce.js` | The sky and the sun. The graphics card paints their rich pictures once and then only looks them up |
| `projector/HolidayScene.js`, `HolidayRegistry.js`, `HolidayName.js`, `WallWords.js`, `holidays/` | The holidays: the colours, the weather and the visitors of the whole day, the little moon that greets, the words of the manager for that day, and the name that calls the greeting back. `holidays/index.js` has one entry for each holiday |
| `projector/CompanionModels.js`, `Astronauts.js`, `SpaceSuit.js`, `GoldenVisor.js`, `Comet.js` | The friends of a planet, and the comets |
| `projector/HolidayFriends.js`, `ChristmasGrove.js` | Who takes the place of a friend on a holiday, and the firs of a planet at Christmas. They are toys of `holidays/` |
| `projector/FriendShapes.js` | The shapes of holiday friends and astronauts: a rich one from close by, a light one for the wide wall. All planets share them, and one that nobody shows leaves the graphics card |
| `projector/CelebrationEffect.js`, `WallPresentation.js`, `messages.js`, `fonts/` | The words on the wall, in English and French, in the two fonts the room serves |
| `projector/CameraController.js`, `GalleryView.js` | Camera and OrbitControls behavior, and where the wall looks from |
| `projector/PlanetLoader.js`, `PlanetAnimator.js` | Planet loading, lifecycle and animation, and the three shared orbits |
| `projector/OrbitLines.js` | One line per shared orbit, bright behind each planet on it |
| `projector/PlanetVisits.js`, `VisitPlan.js` | The camera that welcomes a new planet and visits the others in turn; the plan says whose turn it is (three-free) |
| `projector/StrokeReplay.js`, `StrokePaintTimeline.js` | Paints a new planet line by line: when each line comes, and what shows beneath it until then (the timeline is three-free) |
| `projector/PictureRate.js` | Lowers the sharpness of the wall on a computer that cannot keep up (three-free) |
| `projector/ProjectorBehaviorController.js` | Runtime display/behavior policy |
| `projector/ManifestStrokeSurface.js` | Every planet body: material, raised bevelled geometry, surface-ready hooks |
| `projector/ManifestMaps.js`, `ManifestMapsWorker.js`, `ManifestMapsClient.js` | Surface maps built from the drawing manifest, off the main thread (three-free) |
| `projector/PaintedColour.js` | The colours of a planet, painted at four times the size of its relief (three-free) |
| `projector/ReliefFields.js`, `BeveledPatchRelief.js` | Bevel/distance/crease arithmetic (three-free) and relief geometry |
| `projector/PlanetBody.js` | The light body of the wide view, made from the full one |
| `projector/ProjectorSnapshotPublisher.js`, `CardLight.js`, `CardFriends.js` | The picture for the printed card, with a light, a finish and friends of its own |
| `projector/FrontViewProjection.js` | Front-view ("Like the drawing") projection maths |
| `*Rings*.js`, `HighFidelityPlanetFeatures.js`, `Reference*.js`, feature modules | Rings, craters, mountains, companions and theme stages |

### Projector composition rules

Planet rendering has accumulated specialized stages over time. Some of those
legacy stages still extend `PlanetEntity` at runtime. That mutation is technical
debt, but **the order is no longer implicit**: every active installer is named
and declared once in `PLANET_RENDER_STAGES` in `galaxy.js`, then installed by
`PlanetRenderPipeline`.

Rules for future work:

1. Add/reorder an active planet-render stage only in `PLANET_RENDER_STAGES`.
2. Keep stage names unique and treat their order as part of the visual contract.
3. Prefer new explicit collaborators/context transforms over adding more
   prototype wrappers; migrate legacy installers incrementally when touching
   them rather than performing a high-risk whole-project rewrite.
4. Remove superseded renderer modules instead of leaving alternate dormant
   implementations beside the live path.
5. Keep every projector runtime asset self-hosted. `make arch`, main CI and
   Projector CI scan `index.html`, `galaxy.js`, and `static/projector/` for
   public-network references.
6. Run the browser/WebGL contracts for visual changes with
   `make check-projector`. A pull request only runs the core `check_projector.py`
   smoke contract.

This gives the projector an enforceable boundary while allowing the remaining
runtime-extension debt to be reduced safely, stage by stage.

## Testing strategy

| Suite | Location | Speed | What it proves |
|-------|----------|-------|----------------|
| Python domain | `houston/tests/unit/domain/` | instant | Rules in isolation |
| Python application | `houston/tests/unit/application/` | instant | Orchestration, via fakes |
| Python infrastructure | `houston/tests/unit/infrastructure/` | fast | Real disk, real Pillow, injected clock |
| Python unit tests on Windows | `windows-unit-tests` in `ci.yml` | fast | The same unit suite on `windows-latest` |
| Native Windows installer | `windows-installer.yml` | slower | Builds `KidsGalaxyServer-Setup.exe`, silent install, upgrade, `/health`, Private firewall, service recovery, uninstall |
| Windows installer release | `publish-windows-installer.yml` | slower | A `vX.Y.Z` tag publishes the setup file and its SHA-256 checksum |
| Python integration | `houston/tests/integration/` | fast | HTTP contract end to end |
| Kotlin domain | `android/app/src/test/.../domain/` | instant | Projection math, drawing rules |
| Kotlin presentation | `android/app/src/test/.../presentation/` | instant | ViewModel state machine |
| Android connection | `android/connection/src/test/` | fast | Shared connection/discovery behavior |
| Android look | `android/look/src/test/` | fast | Every word can be read on every colour and on the sky |
| Kid tablet screens | `android/app/src/test/.../ui/` | fast | Phones and tablets, both languages, touch targets, launch; keeps a picture of every screen |
| Projector JavaScript syntax/offline | `projector-ci.yml` | fast | Every active ES module parses and stays self-hosted |
| Projector browser/WebGL | `scripts/check_projector.py` and focused renderer checks | slower | Real scene boot, kid geometry, coverage, ring/body fidelity |

Run the normal application gates with `make verify`. Run the projector contract
locally with `make check-projector`. Projector CI runs the quick ones on every
push and pull request to `main`. The long ones play at night and before a release
([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md)).

The path from a short-lived branch to a tagged release is defined in
[BRANCHING.md](BRANCHING.md) and [AI-DLC.md](AI-DLC.md): work opens a pull
request to `main`, merges after green CI and Léon's approval, and is tagged
on `main` when Léon decides the version may go to a room.
