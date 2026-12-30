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
- A phone without a card reaches one thing at the tablet door: `/get/<code>`, over
  a plain link that closes after 10 minutes. The app behind it holds no ID card. The
  server refuses to share one that does, and no log shows the code. See
  [ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md).
- GitHub Actions workflows declare `permissions: contents: read`, pin
  third-party actions to commit SHAs, verify downloaded ktlint and hadolint
  checksums, and assemble signed release APKs on every pull request.
- CI audits pinned Python dependencies with pip-audit. Dependabot watches
  GitHub Actions, pip, Gradle, and Docker.
- A pull request takes one quick look at the wall and at the setup and manager
  pages. The long checks of the wall play at night, before a release, and with a
  button. When a night is red, GitHub opens an issue. CI test, Docker, certificate,
  and Android jobs start without waiting for lint, and stale pull-request runs
  cancel automatically.

### Changed

- The server-side directory, Compose service, and local image moved from
  `pi-server` and `kids-galaxy-pi-server` to `houston` and
  `kids-galaxy-houston`. Bench publishing uses `HOUSTON_BIND`. Room scripts
  move leftover uploads, state, and certificates out of the former folder,
  retag the former image, and still restore a safety copy that used the
  former layout.
- **Every planet is large and always on the wall.** Twelve planets share three
  orbits instead of having one each. At 1080p a planet is never smaller than
  75 pixels (most were 24 to 43), none leaves the wall during its turn, on
  projectors of any shape, and the sun lights all of them. Two planets still
  never touch, rings included, and a planet keeps its place when others leave.
- **Brush strokes are clean from close by.** The colours of a drawing are painted
  at four times the size, and the raised paint follows the line the child drew.
  The printed card keeps its framing, light and colours; its brush edges are
  smoother too.
- **A sky worth looking at.** The sun has a moving surface and a soft golden edge.
  Behind it stands a Milky Way with clouds of dust, and stars of many sizes and
  colours. Every theme brings its own colours to the sky, and Night sky and
  Remembrance Day stay quiet. The moon has craters, the satellite has gold foil
  and solar panels, and comets have two real tails. Holiday lights and dust are
  soft and round.
- **Every planet gets its moment.** When a planet is launched, the wall glides to it
  and the child's lines are painted one after the other, each on top of the one
  before. When nobody launches, the wall visits every planet in turn and says whose
  it is. Planets that arrive together wait for each other, less than a minute. Whoever
  turns the view by hand has it for a minute, but a new planet is still welcomed. The
  manager can turn this off with **Visit each planet**, and the wall stays where it
  is when the computer asks for reduced motion.
- A new planet is painted in Calm sky too, the setting most rooms use. Night sky and
  Remembrance Day show it finished.
- The picture for the printed card is ready before the painting starts.
- The integration tests on GitHub run on the Python of the room's image, 3.15. They ran on
  3.12, so nobody would have seen a program that works on one of them only.
- **The printed day card is easy to read from the table.** The steps have numbers, what one
  should see stands under each step, and the checks have boxes to tick. The help for a wall
  that does not open is on the card now. The PC is turned on before it joins the Wi-Fi,
  and the room scripts run in Ubuntu, not in PowerShell.
- **The wall writes in the room's own letters.** The newest planet is named at the
  bottom left, like a caption, with one sentence at a time under it and no emoji. The
  words leave after 30 seconds. The manager can choose another time, or **Always**.
  Both fonts come from the room, so every computer shows the same wall.
- **A new room shows planets "Like the drawing".** A room that saved its settings
  keeps its look, and an older manager tablet that does not know the setting now
  leaves it alone instead of switching to Classic.
- **The kid tablet looks like the wall.** The sky, the letters and the colours are
  the same. Shapes and friends are pictures of the real things, made by the wall's
  engine, instead of emoji. The planet is large, round and lit while a child paints
  it, and its friends go round it before the launch. At the launch the planet leaves
  over the top of the tablet, and the words point to the wall: **Look at the wall!**
- **Lines are as thick on the wall as on the tablet.** The brush is now measured
  against the planet and not in pixels, and a drawing keeps its place when the
  tablet is turned.
- On a tablet that lies on the table, the tools are beside the planet, within reach
  of a thumb. Every button is at least 48 dp, and a test holds that for phones and
  tablets of seven sizes in both languages.
- **The manager tablet looks like the wall too.** It has the words and the pictures of
  the manager page: the planets as the wall shows them, the themes as pictures of the
  sky, and both ways a drawing can lie on a planet. Press a planet to print its card,
  save it for 3D printing or remove it. **Before you leave** says what it does, then
  asks. With the calendar, a press on a day skips it.
- **The manager tablet looks at the room by itself**, every 4 seconds while it is on the
  screen, so it has no Refresh button. A press shows at once. When the computer does not
  answer, every tab says so until it does, and an orange dot on **Health** means that the
  wall or the computer needs a look.
- **A code closes by itself when its tablet is linked**, and the list names the tablet.
  Linking has the look of the wall on both tablets, with a frame for the code.
- **The wall stays smooth on a slower computer.** When too many pictures come
  late, it is drawn with a few pixels less, step by step, and the pixels come
  back when the computer has cooled down. The words stay sharp.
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
- A long scribble reaches the wall much sooner: building its planet takes up to 40
  times less. An ordinary drawing takes about a quarter of a second, while the wall
  keeps moving.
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

- **Every holiday has its own sky.** When the wall opens, a little moon in the dress of the
  holiday greets for half a minute: a cabin in the snow at Christmas, a campfire and
  lanterns for the Fête nationale, pumpkins and ghosts at Halloween. Then it leaves, and
  the name of the holiday, beside "Kids Galaxy", brings it back with a click. All day the
  sky has the colours of the holiday, its weather and a visitor now and then: the sleigh
  under the northern lights, wild geese in front of the harvest moon, fireworks that draw a
  maple leaf. The planets pass in front of all of it, and Remembrance Day stays quiet.
- **The friends of a planet dress up.** On five holidays somebody else takes the place of the
  astronaut and of the satellite: Cupid and a heart with wings on Valentine's Day, a
  leprechaun and a pot of gold on St. Patrick's Day, a rabbit on a carrot and a painted egg
  at Easter, a little witch and a pumpkin at Halloween, Santa and a gift at Christmas. They
  always show the children their faces. After the holiday the friend that the child chose is
  back. At Christmas, firs with lights grow round the mountains of a planet.
- **Every friend is whole on the printed card.** Each one has a corner of its own. Before, a
  friend could stand in front of the drawing, or be hidden behind the planet.
- **Astronauts in real spacewalk suits.** The crew has three: one waves, one drifts, and one
  in orange flies on its backpack. They have a golden visor, lamps, a Canadian flag and a
  safety rope. A planet keeps the same astronaut. The children see the new one on their
  tablet, where they choose the friends of their planet.
- **A calendar for the holidays.** Each one begins days before, so that the children see it:
  Christmas on December 1, Halloween on October 15, Easter two weeks early. Valentine's Day
  and St. Patrick's Day are new. The Sky tab, on the manager page and on the manager
  tablet, shows the dates of every holiday, what is on the wall now, and what comes next.
  When two holidays meet, the one whose day comes first has the wall until its day is over.
- **A sky for one day.** **Today only**, on the manager page and on the manager tablet,
  dresses the wall for a birthday, or for any other day, with a few words such as "Happy
  birthday, Léa!". They greet in large letters and then stand small beside "Kids Galaxy". At
  midnight the wall goes on as before and the room has forgotten the words. "Erase the
  names" removes them too.
- **The setup page asks for the province**, because each one has its own holidays. The time
  zone proposes it.
- **One link for the Windows installer.** It is the first thing in the README, in both
  languages, and needs no GitHub account. Every merge to `main` puts the newest installer
  that passed its test behind it.
- **A new tablet gets its app by QR code.** On the room computer and on the manager
  tablet, **Add a tablet** shows three steps side by side: join the Wi-Fi, get the app,
  link it to the room. Each has its own code, the golden button is always the next one, and
  no cable or Internet is needed. A page in the language of the phone gives the app and
  shows the next taps. An iPhone is told that it needs Android. The Wi-Fi is typed once.
  The screen of the manager tablet stays on while a code works.
- `bash scripts/build_tablets.sh --share` builds both apps without an ID card and puts
  them in `houston/apps`. The Windows room reads `%ProgramData%\KidsGalaxy\apps`. When a
  file is missing, the page says where to put it.
- **A guide for a Windows room without Ubuntu**, in
  [English](docs/user/en/windows.md) and in [French](docs/user/fr/windows.md): install,
  each day, update, safety copy and removal.
- **Daily Windows controls for Houston (Phase 4).** Start Menu shortcuts and a
  tray icon open the wizard, the wall, and the manager page, and they start or
  stop Houston without leaving a stale projector stream. An optional WebView2
  window hosts the same loopback `/setup` page. An upgrade keeps room data and
  the mTLS cards. Secret folders stay with SYSTEM and Administrators. A tagged
  release publishes `KidsGalaxyServer-Setup.exe` and its SHA-256 checksum.
  The build stays unsigned unless a signing certificate is supplied.
- **Native Windows installer for Houston (Phase 2).** `KidsGalaxyServer-Setup.exe`
  installs embedded Python, Houston, nginx, and WinSW without Docker Desktop.
  Program files live in `C:\Program Files\Kids Galaxy\Houston\`. Room data stays
  in `%ProgramData%\KidsGalaxy\`. The Windows services keep FastAPI on loopback
  and tablets on the mTLS door. The firewall rule is Private only. Start Menu
  shortcuts open the setup wizard, the projector wall, and the service logs.
  CI builds the installer on `windows-latest` and keeps the `.exe` as an artifact.
- **Native Windows compatibility for the server (Phase 1).** Houston now locks
  files, writes OpenSSL config paths, and formats certificate index dates
  without POSIX-only calls. Linux still uses `flock`, `umask(0o077)`, and
  owner-only secret modes. CI runs the unit suite on `windows-latest`. The
  installer is planned in
  [ADR 0008](docs/decisions/0008-windows-native-server.md).
- **Bilingual first-run wizard on `/setup`.** The loopback page walks the adult
  through language, the room name, Calm sky, the network check, the manager
  tablet, the kid tablets, and a ready screen. English and Québec French stay
  in step. The page still answers only on the computer itself. It asks which Wi-Fi
  the tablets use, the one of the room or the one of a home. Both keep the cards.
- **The manager tools on the room computer.** Run `bash scripts/open_manager.sh`,
  or use the shortcut "Kids Galaxy manager" on the Windows desktop, and choose a
  PIN. The page does what the manager app does: print, save for 3D printing and
  remove planets, erase the names, choose the sky, see the room health, and link
  tablets with a QR code, the first one included. No app or cable is needed. The
  page exists only on that computer, locks after 10 minutes without use, and
  stays hidden when the wall would show the same picture. A forgotten PIN is
  reset with `bash scripts/reset_manager_pin.sh`.
- The setup page has the look and the words of the manager page. It shows the line
  to run, says when a setup code is wrong and when the tablet is linked, and hides
  while the wall would show the same picture.
- The kid and manager apps fit compact Android phones, with layout checks at
  360×640, 360×740, and 412×915. Device Owner kiosk mode stays for dedicated
  wiped tablets.
- Kid screens keep starlight text on the dark space backdrop, including when
  the device is in system light mode.
- Calm sky starts on, so a new room wall already moves slowly.
- Tablets can join a room by scanning a one-time QR code. The standard kid and
  manager apps no longer need a cable for that pairing. Locked kiosk mode still
  needs a factory reset and USB.
- The manager app has a Tablets tab to add, remove, and link a tablet again.
- Dependabot also groups weekly Docker updates for `/houston`.
- A gentle rim of air surrounds each kid planet. Night sky and Calm sky stay
  still: stars do not twinkle.
- When a planet arrives, the child's own brush strokes paint themselves onto it
  over about three seconds. Planets restored from the gallery skip that painting.
- The kid tablet screens sit on a still starfield with clearer step chips.
- The Sky tab of the manager tablet can slow the wall with **Calm sky**, hide wall
  names and messages with **Clean wall**, and choose a **Night sky** theme. The wall
  also slows down when the projector asks for reduced motion.
- Kid planets keep their own places on the orbits, so they no longer overlap.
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
- **Planet look** on the manager tablet's Sky tab. **Classic** keeps the
  current rendering: the canvas is read as a world map, wide marks wrap round
  the planet and the polar twist swirls it. **Like the drawing** reads the disc
  the child painted in as the face of the planet, so the drawing is what the
  room sees from the front and its mirror image covers the back; a stripe across
  the disc still closes into a ring. Switching rebuilds the planets already on
  the wall without celebrating them again. Stored as `planet_rendering`
  (`classic` | `front-view`) in the galaxy behavior.

### Fixed

- **The answers on the setup page change the room.** Tablets see the name that was typed
  there, within half a minute. A holiday begins and ends at midnight in the chosen time
  zone, and Saskatchewan has its own. Before, the page kept both and nothing used them.
- **The setup page stays still.** An open list stays open, the keyboard keeps its place,
  and a save that fails forgets nothing. The five steps stand beside the card and can be
  opened again. Every problem is said once, with its repair. The page fits the small
  window of Windows, writes dates in words, and works again after it was closed: the last
  step has a place for the code of the Start menu.
- Opening the setup page again no longer puts Calm sky and the language of the wall back
  to what they were on the first day.
- A sky chosen with **Manual** is on the wall also when the calendar skips that holiday. The
  wall stayed with the everyday sky.
- The setup page asks Windows about its firewall every half minute instead of every two
  seconds, and every few seconds while something is wrong. It says when the room is not
  announced on the network, and no longer names `galaxy.local`, which answers nowhere.
- Two rooms with the same name on one network can both be found. So can a room with a long
  name with accents.
- **The setup window of Windows opens.** It kept its files in Program Files, where a
  person may not write, so the browser opened instead. Now it is sharp on an enlarged
  screen and fits a small one. From there the wall opens on the projector, and the
  settings of the network open in Windows. The wall also goes to the projector from the
  Start menu and from the tray.
- **The Windows room says what happens.** The tray tells when Houston is ready and when it
  is stopped, with a planet that turns grey. **Service status and logs** is a box that
  waits, instead of a window that closed at once. Start and Stop say when something went
  wrong. The setup code stays in front of the page that asks for it. All of it also works
  under an everyday Windows account that did not install the room.
- **Setup never takes another galaxy for its own.** While a room in Ubuntu or Docker holds
  port 8000 or 8443 on the same computer, setup stops and names the port and the program.
  A failed setup shows its reason, and not only the name of a log.
- Setup removes every program file of the version before, and an uninstall leaves only the
  room data. When the old Houston does not stop, setup changes nothing and says so. After
  an update there is one planet beside the clock, and no longer two.
- **A tablet that was removed finds its way back.** It says "This tablet is no longer
  linked" at its start or at the next planet, and one QR code links it again. Before, a
  child read that the planet was wrong, and an adult that the server did not answer. The
  same happens when a card ends: after one year for a manager tablet that was linked with
  a code. A kid tablet in lock mode can read the code too.
- **A linked tablet can go to another room**, or to a room that was installed again. Hold
  the galaxy name, answer the question, choose Change the galaxy, and scan the QR code of
  the room.
- After an update, an Ubuntu room uses the new rules of the tablet door at once, and not
  only after a restart of the computer.
- Setup on Windows waits until Windows let go of the old services. Installing again over a
  Houston that kept failing could stop halfway.
- **The native Windows installer works on a clean PC.** Houston 0.3.3 ships a
  reviewed `openssl.cnf` and points every OpenSSL call at that file. A PC
  without Git or a system OpenSSL config can create the room cards. A failed
  setup no longer shows the success page. The finish page names the Houston
  tray instead of `powershell.exe`. If WebView2 is missing, the wizard opens
  in the default browser with no dialog. If Houston is not ready, the shortcut
  says so in English or French and points to `install.log`. Running setup again
  after a leftover `ca.key` finishes the install.
- **French Windows can lock the room cards and read the French messages.**
  Setup grants secret folders by SID, so `Administrateurs` and `Système` are
  not looked up by their English names. Shipped PowerShell scripts and the
  Inno Setup file are UTF-8 with BOM, so Windows PowerShell 5.1 shows
  `prêt` instead of broken letters.
- **A leftover locked certs folder no longer blocks setup.** Houston 0.3.3
  takes ownership by SID, grants SYSTEM, Administrators, and the installing
  account, then removes inheritance. A folder left with no usable ACEs after
  the 0.3.1 failure is opened again, and setup finishes.
- **The Houston tray no longer leaves an empty PowerShell window.** Houston
  0.3.4 starts the tray, and the other hidden setup steps, through a
  windowless launcher. Windows 11 with Windows Terminal as the default
  console host no longer opens a visible tab that would kill the tray if
  closed. While setup waits for Houston, `install.log` says that it is
  waiting instead of recording the expected connection error.
- **Native Windows setup can link the first tablet.** On a fresh room,
  `/setup` opens pairing with Link a tablet. After a manager exists, the
  Start menu and the tray run an elevated pairing script. The page never
  asks a Windows room for Ubuntu or bash.
- A browser on the tablet door sees a short page instead of raw JSON. The Windows
  firewall probe reads Public and Private correctly.
- A room on its own hotspot had "no local network address yet" on the setup page while
  its tablets were connected. The page now finds the address as the announcement does,
  and a room inside Windows shows the address of Windows.
- The app finds its own code when the camera sees several.
- The local Docker bench stays on loopback by default. Set
  `HOUSTON_BIND=0.0.0.0` to publish port 8000 for a real tablet on Wi-Fi.
  The emulator still uses `10.0.2.2:8000`. Field rooms keep FastAPI on
  loopback behind the mTLS gateway.
- Manager picker and health copy now say system / système.
- **The picture of a planet is whole and in the middle again.** On a slow computer
  the planet was small and in a corner of its picture. On a screen that Windows
  enlarges to 200 % only a corner of the planet was left. This was so on the printed
  card and in the manager tools. Old pictures are replaced when the wall page opens.
- The Tablets tab closed the manager app when the computer did not answer.
- A linking code that arrived after someone had gone back opened on the manager tablet.
  It is now cancelled.
- **Tablets read the QR code more surely.** Some cameras put extra bytes at the end of
  every line of a picture, and that tore the code. A tablet that has only a front camera
  closed the app. The camera also stayed on after the code was read, and after allowing
  it in the settings there was no way on.
- **A room without internet starts again.** `setup_room.sh`, the line the guides
  use to repair a room, rebuilt the image every time, and that needs the
  internet. It now starts the program that is already there, and the Windows
  sign-in no longer rebuilds at all.
- Linking a tablet with a QR code works on Ubuntu 22.04. The signer needed
  Python 3.12 and stopped at once on 3.10, while setup said the room was ready.
  It also stopped when a client left early, kept its old files after an update,
  and was not started after a restore. Setup and the room check now say whether
  it answers.
- Several tablets can launch at the same moment. On a full sky, up to one launch
  in nine failed when five tablets launched together.
- A drawing made during several minutes is no longer refused. The server thins
  a very long line instead, by less than a child can see.
- Tablets find the room when the Wi-Fi joins late or the router gives a new
  address. Announcing the room no longer holds the server up for 11 seconds.
- "Before you leave" and the safety copy only remove words that children typed.
  A planet called "moon" used to take the moon away from every other planet, and
  the sky lost its order. The last name also leaves the wall now.
- Pictures of deleted planets are deleted too. They stayed in the room memory,
  even after "clear all".
- The room check sees the second cancel list, the room card, and the card of each
  tablet. An expired second list locked out every tablet linked with a QR code,
  and `renew-crl` did not renew it. A manager tablet linked with a QR code stops
  after one year. The check now says so a month before.
- Setup works from any Linux account, refuses `sudo`, and shows the line that
  repairs files of another account. A stale signer file no longer stops an
  unrelated program.
- An update that cannot be built puts the old files back. An update is no longer
  undone because a running room looked stopped.
- The installer opens the Linux firewall for an ordinary user, repairs a
  half-started room, and gives a next step for each missing program.
- After a power cut, Chrome no longer covers the wall with "Restore pages?". The
  wall opens in Microsoft Edge when there is no Chrome. Run the sign-in line from
  `print_windows_commands.sh` once more to refresh the Windows task.
- Holiday themes follow the calendar of the room and change at midnight without
  a reload. The wall asks the computer to keep the screen on.
- When the newest planet leaves the wall, its name leaves with it. The wall then
  names the next newest one, or says that it waits for a planet.
- A planet launched at the moment the wall looks at the gallery stays on the wall.
  The answer was older than the launch and took the planet away again, for up to
  five minutes. In the same way, a planet that was just removed could come back.
- After the browser lost the graphics card for a moment, planets keep the light of
  the studio. They looked flat until the next reload.
- A new room says "Waiting for a planet…" on the wall. The words were there, but
  could not be seen.
- The setup page can link the first manager tablet with a QR code again. In a room
  prepared with `setup_room.sh` it always said that a manager tablet was linked:
  it counted the card that waits for a tablet prepared with a cable.
- The Health tab shows a launch that crashed on the server. It no longer says
  "The wall is connected" when no wall is open: it mistook Docker's own health
  check for the wall.
- The Linux hotspot script finds the Wi-Fi card, and keeps the old hotspot when
  there is none.
- The projector no longer sees HTTP 500 when a planet image is removed
  while the wall is still fetching it. A vanished upload now returns 404.
- nginx 1.27.4 and later now pick up a rewritten cancel list on reload.
  The combined CRL keeps the same inode for Docker bind mounts, and its
  timestamp advances so a cached copy is not reused.
- Long planet names with no spaces stay visible on the wall.
- The French connection prompt is again « Ou entrer une adresse ».
- Spiky-planet help text is present in English and French.
- The baubles that float on the wall at Christmas are glossy glass ornaments with
  a specular highlight, a metal cap, and a hook on top.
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
