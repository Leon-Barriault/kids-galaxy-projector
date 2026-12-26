# Unreleased

Work merged to `main` and not yet tagged.
Keep this file in [Keep a Changelog](https://keepachangelog.com/) form.
Move a version section into [CHANGELOG.md](CHANGELOG.md) when `vX.Y.Z` is
tagged on `main`, then leave a fresh `Unreleased` heading behind.

## Unreleased

### Security

- Authorization is on unless the process opts out with `INSECURE_DEV=1` or
  `AUTHORIZATION_ENABLED=false`. Wildcard CORS is no longer the default.
- Field `make pi-up` starts the mTLS gateway. Bench Compose binds loopback.
- `/uploads` requires the projector or manager role. Logs keep planet IDs.
- Request bodies are capped before buffering. Planet files are written atomically.
- Room backups are encrypted. Restore checks the checksum and rejects links.
- Certificate scripts keep passwords off the process list. The Windows firewall
  opens 8443 and 5353 to the local subnet only.
- Kid and manager ProGuard keep rules now name the real transport packages.
- QR enrollment pins the room CA with PKIX, burns setup tokens behind a local
  code, and publishes a combined CRL that nginx reloads after revocation.
- GitHub Actions workflows declare `permissions: contents: read`, pin
  third-party actions to commit SHAs, verify downloaded ktlint and hadolint
  checksums, and assemble signed release APKs on every pull request.
- CI audits pinned Python dependencies with pip-audit. Dependabot watches
  GitHub Actions, pip, Gradle, and Docker.
- Projector WebGL acceptance runs as three parallel shards behind the existing
  `Manifest-driven WebGL acceptance` check. CI test, Docker, certificate, and
  Android jobs start without waiting for lint, and stale pull-request runs
  cancel automatically.

### Changed

- Local Docker / `INSECURE_DEV` starts now mint a self-signed CA and server
  certificate when none exist or the local cards are expired, so Manager QR
  enrollment works on a laptop bench. Secure rooms still refuse missing or
  expired certificates with a structured error, and the Manager QR screen
  shows a localized retry message. Relink retry keeps the same tablet id,
  and local bootstrap refuses to overwrite a real room CA.
- Kid launch copy now says system / système. The app name Kids Galaxy and the
  Wi-Fi name KidsGalaxy stay the same.
- Release Android builds fail if the server host, client-certificate password,
  or `android/keystore.properties` is missing. Debug builds keep the emulator
  defaults. The certificate password may be supplied as
  `KIDS_GALAXY_CERT_PASSWORD`.
- `android/local.properties` is gitignored. Copy
  `android/local.properties.example` for local SDK and debug-host settings.
- Manager release builds now run R8, matching the kid app.
- The galaxy wall runs faster and barely pauses when a drawing arrives.
  Measured with the real server and Chrome on an Intel Iris Xe, 12 planets at
  1920×1080:
  - frame time 24.3 ms → 17.6 ms (same page, A/B): the sun's shadow cube
    drops from 2048 to 1024 per face and only ringed planets' bodies cast;
  - the longest frame when a drawing arrives drops from 1.3–1.4 s to
    0.2–0.3 s: nine surface stages whose output was always replaced are gone
    (the finished surface is byte-for-byte identical without them), and the
    surface maps are built in a worker.

### Added

- The kid and manager apps fit compact Android phones, with layout checks at
  360×640, 360×740, and 412×915. Device Owner kiosk mode stays for dedicated
  wiped tablets.
- Kid screens keep starlight text on the dark space backdrop, including when
  the device is in system light mode.
- Calm sky starts on, so a new room wall already moves slowly.
- The manager Galaxy tab is now System / Système. Room health uses a refresh
  icon beside the title.
- Tablets can join a room by scanning a one-time QR code. The standard kid and
  manager apps no longer need a cable for that pairing. Locked kiosk mode still
  needs a factory reset and USB.
- The manager app has a Tablets tab to add, remove, and link a tablet again.
- Dependabot also groups weekly Docker updates for `/pi-server`.
- The galaxy wall has a deeper starfield, a soft nebula wash, and a gentle
  atmosphere rim around each kid planet. Night sky and Calm sky stay still:
  stars do not twinkle, and a new planet appears already finished.
- When a planet arrives, the child's own brush strokes paint themselves onto
  the spinning planet over about three seconds, then settle into the exact
  finished surface. Planets restored from the gallery skip that painting.
- The kid tablet screens sit on a still starfield with clearer step chips.
- The manager System tab can slow the wall with **Calm sky**, hide wall names
  and messages with **Clean wall**, and choose a **Night sky** theme. The wall
  also slows down when the projector asks for reduced motion.
- Kid planets keep their own orbit lanes, so they no longer overlap on the wall.
- The kid tablet asks before Clear wipes a drawing, plays a short rocket launch
  with a haptic tap, and returns to the first step after a successful launch.
- The manager Health tab shows whether the server, the wall, and the tablets
  are talking, plus recent errors.
- Tablets can find the room as `kids-galaxy.local` or `galaxy.local`. Discovery
  keeps CA pinning and hostname checks. A name that is not a room name is
  refused, and typing the address by hand still works. If the saved address
  stops answering, the tablet looks for the same room again, so a router
  address change does not require rebuilding the apps.
- `bash scripts/install_room.sh` and
  `scripts/windows/kids-galaxy-install.ps1` install or refresh a room in one
  command. Both support a dry run, reuse existing certificates, and never print
  private keys or certificate passwords.
- Pushes to `main` publish
  `ghcr.io/leon-barriault/kids-galaxy-projector`, including the `latest` tag.
  Pull requests do not publish the image.
- Documentation: the project adopted AI-DLC. Process docs now describe
  Inception, Construction, and Operations, and trunk-based pull requests to
  `main`. See [AI-DLC.md](AI-DLC.md) and
  [docs/decisions/0004-adopt-ai-dlc.md](docs/decisions/0004-adopt-ai-dlc.md).
- Dependabot now groups weekly updates by ecosystem: GitHub Actions, pip,
  Gradle, and Docker.
- The room installer default published image is
  `ghcr.io/leon-barriault/kids-galaxy-projector:latest`. A room that needs a
  pin uses a published `X.Y.Z` image tag or a `sha-<commit>` tag.

- A small shuttle follows the mouse on the galaxy wall. The page hides the
  system cursor, which left anyone steering the wall with a mouse with nothing
  to follow. The shuttle's nose is the pointer; it turns toward where it is
  heading, fires its engine while moving, and fades out a few seconds after the
  mouse rests or leaves the window. Touch input never shows it.
- **Planet look** on the manager tablet's Galaxy tab. **Classic** keeps the
  current rendering: the canvas is read as a world map, wide marks wrap round
  the planet and the polar twist swirls it. **Like the drawing** reads the disc
  the child painted in as the face of the planet, so the drawing is what the
  room sees from the front and its mirror image covers the back; a stripe across
  the disc still closes into a ring. Switching rebuilds the planets already on
  the wall without celebrating them again. Stored as `planet_rendering`
  (`classic` | `front-view`) in the galaxy behavior; it defaults to classic, and
  older manager builds that do not send it keep working.

### Fixed

- The projector no longer sees HTTP 500 when a planet image is removed
  while the wall is still fetching it. A vanished upload now returns 404.
- nginx 1.27.4 and later now pick up a rewritten cancel list on reload.
  The combined CRL keeps the same inode for Docker bind mounts, and its
  timestamp advances so a cached copy is not reused.
- Long planet names with no spaces stay visible on the wall.
- The French connection prompt is again « Ou entrer une adresse ».
- Spiky-planet help text is present in English and French.
- Christmas mode on the galaxy wall reads as Christmas again. The astronaut
  wears a red suit with white fur trim, a white beard, and a red tuque with a
  white brim and pompom. The satellite carries a wrapped gift, ribbon and bow,
  between its panels. The floating baubles are glossy glass ornaments with a
  specular highlight, a metal cap, and a hook on top.
- GPU memory leak: every planet that left the wall left textures and
  geometry behind (roughness and crease maps, replaced materials and the
  original sphere). After removing all planets the projector is now back to
  its starting counts.
- The wall could keep showing the old planet rendering after **Planet look**
  was switched to **Like the drawing**. Two causes, both fixed. The kiosk
  browser reused cached projector code after an update, because static files
  were served without cache headers; they are now revalidated on every load and
  versioned per build, and an open wall reloads itself once when the server
  starts serving a newer projector. Separately, a behavior refresh that was
  already in flight when the switch arrived could land afterwards and put
  classic back; stale refreshes are now dropped.
