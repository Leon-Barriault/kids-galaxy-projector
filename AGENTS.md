# AGENTS.md — current handoff

Read this file before changing the repository. It records current contracts,
owner decisions, validation gates, branch policy, and failure modes that have
already caused regressions.

---

## 1. What this project is

Children draw a planet on an Android tablet. It appears live in a projected 3D
galaxy served by the server side and rendered in a browser on the projector
machine. The field deployment is local-network only and uses mTLS at the
tablet-facing gateway.

The backend is platform-neutral. Use **server side**, **server-side application**,
or **server** in documentation and discussion. Do not describe it as a Raspberry
Pi server. The server side lives in `houston/`.

Deployable pieces:

| Piece | Where | Stack |
|---|---|---|
| Drawing tablet app | `android/app` | Kotlin, Jetpack Compose, AGP 9 |
| Manager app | `android/manager` | Separate `applicationId` `com.kidsgalaxy.manager` |
| Shared tablet connection | `android/connection` | Discovery, target parsing, mTLS |
| Shared tablet look | `android/look` | Colours, letters, sky and buttons of the wall |
| Server side | `houston/` | FastAPI, Pillow, SSE |
| Projector page | `houston/static/` | Three.js r185, vendored, offline |

`README.md` covers setup, `ARCHITECTURE.md` the layering and projector
composition rules, `DEVELOPMENT.md` local/field workflow, `AI-DLC.md` the
delivery lifecycle, `BRANCHING.md` the trunk-based branch and release model,
and `android/ANDROID_STUDIO.md` Android Studio usage.

---

## 2. Settled owner decisions

Do not re-litigate these unless the owner explicitly asks to change them.

- Gallery size is 12; server retention is up to 30 planets.
- Kid-authored shape and colour composition must remain recognizable on the
  rendered planet. The projector owns the spherical interpretation.
- New tablet uploads keep the original authored drawing and send an explicit
  body/background colour when available.
- Manager and kid tablets are separate applications.
- Print/STL actions are exposed by the manager APK and by the manager page of
  the room computer, after its PIN (owner decision, December 26, 2026, see
  [ADR 0006](docs/decisions/0006-manager-page.md)). The export endpoints require
  the manager role in secure deployments. Owner decision, November 2026: keep
  the role check; app separation alone is not the boundary.
- Delete, clear-all, and other authority-bearing manager operations remain
  protected by the role/auth layer in secure deployments.
- STL v1 is one slicer-friendly radial planet mesh. Rings and orbiting
  companions are intentionally omitted; kid artwork becomes raised relief.
- An app reaches a phone over a plain link that closes by itself. It never holds an
  ID card. Owner decision, December 26, 2026. See
  [ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md).
- The production branch model is trunk-based: short-lived work opens a pull
  request directly to `main`, and release tags are cut on `main`. Owner
  decision, December 25, 2026. See [AI-DLC.md](AI-DLC.md) and
  [docs/decisions/0004-adopt-ai-dlc.md](docs/decisions/0004-adopt-ai-dlc.md).
- The long checks of the wall play at night and before a release, not on pull
  requests. Owner decision, December 26, 2026. See
  [ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md).
- The little moon of a holiday greets for half a minute when the wall opens, and comes back
  with a click on the name of the holiday. It does not stay all day. On five holidays
  somebody else takes the place of the astronaut and of the satellite. The astronaut of
  every other day wears a realistic spacewalk suit. Night sky and Remembrance Day stay
  quiet. Owner decisions, December 29, 2026. See
  [the plan](docs/aidlc/intents/261229-holidays/gates.md).
- The server-side directory, Compose service, and image name are `houston`
  and `kids-galaxy-houston`. Owner decision, December 28, 2026. The former
  path was `pi-server/`.

---

## 3. Architecture and security

### 3.1 Clean architecture

The server-side and Android application code use inward dependencies:

- domain: rules/entities, framework-free
- application/use cases: orchestration through ports
- infrastructure/data: adapters
- API/UI: transport and presentation

`make arch` and CI enforce the important boundaries.

### 3.2 Field transport and manager mTLS

The manager **does have mTLS support**. Do not repeat the historical claim that
it is an HTTP-only field app.

Current release path:

1. A tablet gets a card of its own. The usual way is a QR code: the app makes its key in the
   Android Keystore, and the signer of the room signs a card for it
   ([ADR 0005](docs/decisions/0005-qr-tablet-enrollment.md)). That app holds no card and is
   the same for every tablet. A kid tablet in lock mode gets its card by cable instead:
   `scripts/production_certs.sh` issues a **per-tablet** PKCS#12 into the app assets before
   `assembleRelease`. `houston/certs/generate_certs.sh` remains the lab/CI chain and still
   writes role-specific `client.p12` and `manager.p12`.
2. Release Android builds set `USE_MTLS=true` and HTTPS server URLs. They fail
   if `kidsGalaxyServerHost`, the client certificate password, or
   `android/keystore.properties` is missing. With `-PkidsGalaxyWithoutCard=true` only the
   keystore is needed. Debug keeps emulator defaults.
   The certificate password may be supplied as `KIDS_GALAXY_CERT_PASSWORD`
   instead of a `-P` argument.
3. Shared `MutualTls` installs the client identity and project CA trust.
4. Secure deployment advertises `https` on port `8443` over mDNS.
5. nginx is the tablet-facing mTLS gateway; FastAPI listens on loopback `8000`.
6. The gateway overwrites trusted role headers and derives `kid` / `manager`
   from the verified client-certificate OU.

Network-security resources are split by source set:

- debug: cleartext permitted for bench/LAN development
- release (`src/main`): cleartext rejected

A secure release configuration must fail loudly rather than silently downgrade
to HTTP.

### 3.3 Projector composition

The projector is a first-class subsystem. `galaxy.js` is its composition root.
Active planet-render stages are declared once, by name and order, in
`PLANET_RENDER_STAGES` and installed by `PlanetRenderPipeline`.

Some legacy stages still extend `PlanetEntity` at runtime. That is known
technical debt. Do **not** add another scattered installer call or hidden global
patch. Prefer explicit collaborators/context transforms for new work and
migrate an existing legacy stage when touching it if that migration can be
proven by the browser/WebGL acceptance suite.

The stage order is part of the visual contract. Preserve it unless a deliberate
visual change has matching acceptance coverage.

Superseded renderer experiments should be deleted rather than left dormant
beside the live path.

---

## 4. Validation gates

Run these before considering a change complete:

```bash
cd houston && ruff check . --config ruff.toml
cd houston && ruff format --check . --config ruff.toml
hadolint --config .hadolint.yaml houston/Dockerfile
shellcheck -x scripts/setup_hotspot.sh scripts/start_kiosk.sh \
 scripts/dev-up.sh scripts/setup_room.sh scripts/stop_room.sh \
 scripts/open_projector.sh scripts/open_manager.sh scripts/prepare_kid_tablet.sh \
 scripts/prepare_manager_tablet.sh scripts/build_tablets.sh \
 scripts/setup_host.sh scripts/check_room.sh scripts/backup_room.sh \
 scripts/clear_planet_names.sh scripts/reset_manager_pin.sh \
 scripts/restore_room.sh scripts/update_room.sh scripts/rollback_room.sh \
 scripts/production_certs.sh scripts/check_production_certs.sh \
 scripts/enroll_tablet.sh \
 scripts/create_tablet_keystore.sh scripts/provision_kid_tablet.sh \
 scripts/replace_kid_tablet.sh scripts/wsl_bringup.sh \
 scripts/check_wsl_detect.sh scripts/print_windows_commands.sh \
 scripts/install_room.sh scripts/check_install_room.sh \
 scripts/check_room_scripts.sh \
 scripts/js/run-checks.sh \
 scripts/lib/room.sh scripts/lib/wsl.sh scripts/lib/room_address.sh \
 scripts/lib/install_preflight.sh scripts/lib/enroll.sh scripts/lib/wall.sh \
 houston/certs/generate_certs.sh
cd android && ktlint --relative --editorconfig=.editorconfig \
    "app/src/**/*.kt" "manager/src/**/*.kt" "connection/src/**/*.kt" \
    "look/src/**/*.kt"
make arch
make i18n
make version
cd houston && python -m pytest tests/ -q
bash scripts/check_production_certs.sh
bash scripts/check_wsl_detect.sh
bash scripts/check_install_room.sh
bash scripts/check_room_scripts.sh
cd android && ./gradlew testDebugUnitTest assembleDebug
```

`assembleDebug` without a module qualifier builds both app modules, so a manager
compile error fails the pipeline.

**ktlint must be exactly 1.5.0.**

### Projector gate

Run locally when changing `houston/static/`:

```bash
make check-projector
```

It plays every browser check and takes about ten minutes. Say in the pull request
that you ran it, because the pull request itself only takes a quick look: Projector
CI runs the core `check_projector.py` contract, the reconnect check, and the setup
and manager pages. The long checks play every night and with **Run workflow** on
*Long wall checks* ([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md)).
The syntax job parses every active projector ES module, verifies the runtime
stays offline/self-hosted, and runs the rendering-maths checks
(`make check-render-math`).

---

## 5. Important runtime contracts

### Planet payload (REST + SSE)

```json
{ "has_planet": true, "id": "...", "url": "/uploads/....png", "name": "...", "timestamp": 0 }
```

Gallery response:

```json
{ "planets": [ ... ] }
```

Removal event, same named SSE event `planet`:

```json
{ "has_planet": false, "id": "...", "removed": true }
```

Clear-all event:

```json
{ "has_planet": false, "cleared": true }
```

Names-cleared event. The planets stay, but their names are blank and their
files have new addresses, so the wall reads the gallery again:

```json
{ "has_planet": false, "names_cleared": true }
```

Upload success includes `planet_id`, `name`, and `url`.
Delete success includes `planet_id` and `name`.

Projector code must keep matching `url` / `name`; legacy aliases are fallback
compatibility only.

### Holidays and "Today only"

- `holidays.py` has the days of every holiday and the provinces that keep it. `behavior.py`
  decides which sky the wall shows. No browser and no tablet works out a date.
- `GET /api/behavior` answers with the `settings`, the `effective` sky, and the `calendar`:
  what is on the wall `now`, what comes `next`, and the days of all `holidays`.
- `PUT /api/behavior` with `today_only` (a `theme` and up to 40 letters of `words`) dresses the
  wall until midnight. An older app that does not send it changes nothing about it. The words
  can hold a first name, so `POST /api/planets/clear-names` forgets them too.
- A holiday on the wall has one entry in `static/projector/holidays/index.js`. Who takes the
  place of a friend is in `HolidayFriends.js`. After a change, take the pictures of the Sky
  tab again with `scripts/capture_manager_pictures.py`.

### Export routes

- `GET /api/admin/planets/{planet_id}/preview.png`
- `GET /api/admin/planets/{planet_id}/print.png`
- `GET /api/admin/planets/{planet_id}/print.pdf`
- `GET /api/admin/planets/{planet_id}/model.stl?diameter_mm=...`

These routes require the manager role in secure deployments, by owner decision.
`test_planet_exports_are_manager_only` holds that line; do not open them up.

### Manager page of the room computer

- `GET /manager`, and `/api/manager-page/` with `status`, `pin`, `unlock`,
  `activity` and `lock`. They answer only on the computer itself.
- An open page gets the manager role for the routes the app uses. The wall keeps
  the projector role. `test_manager_page.py` holds that line.
- Reading (`status`, the gallery) never keeps the page open. Only `activity`
  does, and the page sends it when someone uses the mouse or the keyboard.

### A new tablet: Wi-Fi, app, link

- Manager role: `/api/admin/apps`, `/api/admin/apps/{role}/link` (`POST` opens,
  `DELETE` closes) and `/api/admin/wifi`. The setup page has the same routes below
  `/api/setup`, with the setup code. `/api/admin/tablets/enroll-tokens` makes the
  linking code, as before. The manager app asks the same routes. It still links a
  tablet in an older room that answers 404 to `/api/admin/apps`.
- `/get/<code>` is the only path that answers without a card, over a plain link at
  the port of the tablets. Both nginx files hold that line, and
  `test_gateway_plain_door.py` runs them for real. Never put a card, a password or
  a linking code behind it.
- An app that a tablet may get is built with `-PkidsGalaxyWithoutCard=true`
  (`scripts/build_tablets.sh --share`). The server refuses a file with a `.p12`
  inside, one without a signature, and a test build.
- `app-files.yml` signs both apps with the owner's key, on `main` and for tags only.
  `android/app-key.sha256` pins the certificate. Never replace that key: tablets would
  refuse every update. Pull requests use `make_stand_in_apps.py`.
- `/api/join` answers without a card, only while "Add a tablet" is open. `joining.py` and
  `JoinNumber.kt` do the same sum: change both, or neither
  ([ADR 0010](docs/decisions/0010-join-with-a-number.md)).
- A link's code must not reach a log or an error list. `link_privacy.py` hides it.
- The three codes stand side by side, so the app's scanner passes over the two that
  are for the camera (`QrCodeReader.kt`).
- See [ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md).

---

## 6. Projector-specific rules

- Register a new planet in the Map **synchronously**, before its texture starts
  loading. Deferring insertion breaks dedupe, delete-while-loading, and eviction.
- Eviction is by arrival order, not image decode completion.
- The server gives a planet its place, `orbit_slot`, when it arrives, so a reload or a
  deletion does not reshuffle the sky. A slot is a place on one of three shared orbits.
  Change the orbits and the view (`GalleryView.js`) together: `check_orbit_lanes.mjs` holds
  the promise that nothing touches, nothing leaves the wall and nothing gets too small.
- Keep the polling fallback alongside SSE; buffering proxies can otherwise leave
  a projector frozen. Polls must not pile up while the server is down, or they
  fill the browser's connection pool and the wall stops asking.
- End the projector event stream on SIGTERM/SIGINT. Uvicorn will not close an
  in-flight streaming response, and a graceful stop then holds the wall's
  socket until the process is killed.
- The wall treats a missing heartbeat as a dead socket, retries with backoff,
  and does not stop trying.
- A wall with a healthy stream still reads the gallery and the behavior every
  few minutes. Events can be dropped, themes change at midnight, and the
  pack-up script clears names without the server.
- A restored planet must not fire a new-arrival celebration.
- Never replace `galaxy.js` wholesale to make a small change. A historical
  rewrite silently dropped OrbitControls, the star field, fog, orbit rings, and
  sparkle effects.
- Projector runtime assets must never depend on public-network URLs.
- The wall must never run stale projector code. Static files are served
  `Cache-Control: no-cache`, the page loads them from `/static/r/<build>/`
  (a fingerprint of the static files, stamped into a `kids-galaxy-build` meta
  tag), and `/api/planets` returns `X-Kids-Galaxy-Build` so an open wall
  reloads itself once after an update. Keep asset references in `index.html`
  quoted and absolute (`"/static/..."`) so the page rewrite can version them.
- Planet surface maps are built in a module worker (`ManifestMapsWorker.js`).
  Module workers do not see the page's import map, so `ManifestMaps.js`,
  `PaintedColour.js`, `ReliefFields.js` and `FrontViewProjection.js` must never
  import `three`.
  Anything that needs the finished surface (the polar twist, the print
  snapshot) waits on `entity.surfaceReady` or registers a surface-ready hook. The
  painting of a new planet comes later, when the camera is near it
  (`entity.startPainting()`), so a finished surface can still look bare.
- The wall is drawn with the camera that `PlanetVisits.update()` returns.
  `cameraController.camera` stays the wide view. With reduced motion, or with
  `planet_visits` off, the camera never leaves it.
- The words about the newest planet leave after `newest_name_seconds`; 0 keeps them.
  What people need to know, such as how to send the first planet, always stays.
- Shadows are a measured budget: the sun is a point light, so each caster is
  drawn six more times per frame. Planet bodies cast only when ringed, and always
  with their light body, also during a visit. Keep new casters small.
- All twelve planets are on the wall at once. The mesh of a planet shows its
  light body (`wideBody`); the full one (`fullBody`) is for a close look and for
  the printed card. Ask `fullBody` about relief, and measure the wall on a real
  graphics card before adding to it.
- The wall has no pass over the finished picture. On an Iris Xe at 1080p, glow
  and the smooth edges it needs took 15 of 24 ms. A light that glows brings its
  own halo, as `LivingSun.js` does.
- The printed card keeps the light, finish and ring of `CardLight.js` and the
  friends of `CardFriends.js`. Changing the wall must not change a card.
- A planet owns every GPU resource built for it. Materials or geometry a stage
  replaces go to `retire()` and are freed in `PlanetEntity.dispose()`. What all
  planets share carries `userData.kidsGalaxyShared` and is never freed with one.
  `check_wall_memory.py` plays a busy day and counts what is left behind.
- The browser can lose the graphics card at any moment. Pictures the card painted
  itself come back empty, so they are painted again in `GalaxyScene.repaint()`;
  `check_graphics_recovery.py` compares the wall before and after.
- Behavior can arrive from an SSE frame and a REST refresh at the same time.
  `ProjectorBehaviorController` tickets each arrival when it is requested and
  drops results older than what is on screen; do not bypass that. `PlanetLoader`
  does the same for the gallery.
- Visual comparison scripts may provide different lighting/reference profiles,
  but they must share contracts through explicit parameters rather than
  monkey-patching imported module globals.

---

## 7. Android/UI rules

- Touch targets are intentionally at least 48dp.
- Color swatches are radio-button semantics and must have localized accessible
  names for TalkBack; keep the shared `ColorAccessibility` mapping in sync when
  adding a palette colour.
- Destructive manager actions require confirmation dialogs and clear action
  labeling.
- The manager app and the manager page say the same words and show the same
  pictures. Change both. `scripts/capture_manager_pictures.py` writes the pictures
  for both, and `test_manager_pictures.py` holds that line.
- After a change to a screen, look at it: every Android build of a pull request has
  pages with a picture of each screen under **Artifacts** (`PictureBook`).
- Debug and release transport policies differ intentionally. Do not move a
  blanket `usesCleartextTraffic=true` back into the manager manifest.

---

## 8. Traps already sprung

- Never push placeholder content into a real source/test file. One historical
  change replaced 446 lines of integration coverage and left main red across
  multiple commits.
- HTML-escaped Kotlin generics (`\u003c`) in source are invalid; push real source.
- ktlint `chain-method-continuation`: keep chained modifiers formatted exactly
  as the pinned linter expects.
- `StrokePath.strokeWidth`, not `.width`.
- Gallery JSON is an object with `planets`, not a bare array.
- SSE uses named event `planet`; listen with `addEventListener('planet', ...)`.
- A graceful stop that leaves the SSE socket open looks healthy to the wall
  until the process is killed. The browser then stops asking. Close the stream
  from the app on SIGTERM, and time out a silent socket on the wall.
- With AGP 9, Kotlin files outside `src/<set>/kotlin` need `kotlin.srcDirs`. The
  compiler does not look into an extra folder of `java.srcDirs`.
- `manifestPlaceholders` affect `AndroidManifest.xml`, not resource XML. Use
  source-set resource overrides for build-type-specific network policy.
- Do not infer security state from old comments. Verify build config, mTLS
  setup, discovery advertisement, gateway configuration, and tests together.
- Prefer targeted edits and inspect diffs before pushing. Projector changes are
  especially sensitive to accidental whole-file loss.

---

## 9. Current high-value follow-up work

Nothing here is required to keep the current feature set working, but these are
useful next improvements:

1. Continue migrating legacy projector prototype-extension stages into explicit
   stage collaborators as those modules are changed for real features.
2. Keep accessibility semantics covered as new kid/manager controls are added.
3. Measure the wall with a holiday and twelve planets on a laptop with Intel Iris Xe
   graphics, and walk both checklists in a real room
   ([release readiness](docs/release-readiness.md)).
4. Register the developer and the signing key with Google: from January 2027 Android asks
   who made an app ([ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md)).

Dependency versions stay pinned unless a deliberate upgrade is requested.

---

## 10. Working method and branch policy

TDD and clean architecture are the default. Prefer small, conventional commits.
Do not start or leave unrelated work while CI is red. For projector work, use
the real browser acceptance suite rather than reasoning from screenshots or
module syntax alone.

Follow [AI-DLC.md](AI-DLC.md) and [BRANCHING.md](BRANCHING.md):

- AI proposes. Léon decides. Each activity follows plan, ask, approve, build.
- A feature starts with Inception: intent, specialist review, stories, units,
  and a Bolt plan. Do not write product code for a feature until Léon records
  Gate 1.
- A Bolt lasts hours to a day. Implement it on a short branch from `main`.
- Open the pull request into `main`. Keep CI green. Run specialist reviews in
  parallel.
- Merge to `main` only after Gate 2: Léon's approval, or a written delegation
  of that approval.
- Tag releases on `main` as `vX.Y.Z` after Léon's release decision.
- Treat an urgent fix as a normal short branch to `main`.
- Never block a Bolt on an unrelated Dependabot pull request.
- Keep English and French user-facing text in the same pull request.
- Delete the short-lived branch after merge.

`main` is both the integration branch and the field-ready branch.
