# Changelog

Released versions of Kids Galaxy Projector, in
[Keep a Changelog](https://keepachangelog.com/) form. Work merged to `main`
that is not tagged yet is staged in [UNRELEASED.md](UNRELEASED.md).

## [1.7.0] - 2027-01-01

The physical release validation is still open, as for 1.6.0. Nobody has tried the number on
the manager tablet with real tablets yet.

### Added

- The manager tablet shows the number of a new tablet too, with Allow and No, refuse. The QR
  code stays for a tablet that finds nothing.

### Fixed

- A forgotten manager PIN has a way out on Windows: Forget the manager PIN in the Start menu.
  The planets and the tablets stay.
- The wall asks again for a picture of a planet that did not load.
- A drawing that a tablet sends twice, because the answer was lost, becomes one planet.
- A power cut while a planet arrives no longer leaves an empty planet on the wall.
- A tablet says when the room is another one, or was erased, and looks for the room that is here.
- Two adults can add a kid tablet and a manager tablet at the same time. One closed the door
  for the other.

### Changed

- The Windows gateway no longer writes a line for each request into a file that nothing limits.
  Errors are still written.
- The server opens only PNG and JPEG pictures, also when a file says that it is something else.

## [1.6.0] - 2026-12-31

The physical release validation is still open, as for 1.5.0.

### Changed

- The wall shows twenty planets at a time instead of twelve. They are as large as before.
- The moon, the satellite, the stars and the astronaut go round their planet in about
  twenty seconds, also in the calm sky. It took more than a minute, and looked like a stop.

## [1.5.0] - 2026-12-30

Joining with a number was tried with one real phone and a Windows room. The rest of the
physical release validation is still open, as for 1.4.0.

**Tablets that were linked with a QR code in 1.4.0 or 1.4.1 have to be linked once more.**
Update their apps first.

### Added

- A new tablet no longer needs the third code. Its app finds the room by itself and shows a
  number. The manager page and the setup page show the same number, and an adult chooses
  Allow. The QR code stays for a tablet that finds nothing
  ([ADR 0010](docs/decisions/0010-join-with-a-number.md)).
- The uninstaller asks whether to erase the room too: its planets, settings and tablets. A new
  installation that finds an old room asks whether to keep it.
- The list of tablets shows manager tablets and kid tablets apart, the name of each
  device, and when it was last opened. The removed ones can be cleared from it. Their
  cards stay refused.

### Changed

- The computer of the room can remove the last manager tablet.
- A removed tablet can come back with a number too, without a QR code.
- The night checks try a linked tablet on an emulated Android too.

### Fixed

- A tablet that was linked with a QR code could not talk to the room afterwards: "The system
  server does not answer". Its key was not allowed to open a secure connection. A tablet
  linked by an older app shows the linking screen again. Link it once more.

## [1.4.1] - 2026-12-30

Physical release validation is still open, as for 1.4.0.

### Fixed

- **The QR code for the app works right after the installation.** Version 1.4.0 had the
  three steps, but no app to give: somebody had to build both apps with Android Studio
  first. The Windows installer now brings them, and an Ubuntu room fetches them when it is
  installed or updated (`scripts/get_app_files.sh`). The link still closes after 10 minutes,
  or with Stop sharing.

### Changed

- GitHub builds and signs both tablet apps with the key of the project. They are on the page
  of the version too. A tablet that has an app with another key must remove it first.
- The test of the Windows installer downloads both apps through the tablet door, as a phone
  does.

## [1.4.0] - 2026-12-30

From this version on, every part has the number of the version. The kid tablet and the
manager tablet (both versionCode 10400), the server and the Windows setup are all 1.4.0.

Physical release validation is still open in
[docs/release-readiness.md](docs/release-readiness.md). Run that checklist on
the real tablets, gateway and projector before a room is updated to this tag. A Windows
room has [its own list](docs/windows-native-field-checklist.md).

**An Ubuntu room of version 1.3.0** updates with the same line as always. The update stops
once, because the folder of the server has another name now, and says which line to paste
next. The old program runs until then.

### Added

On the wall:

- **Twelve skies for special days.** Valentine's Day, St. Patrick's Day and birthdays are
  new, and the nine others have a new look. When the wall opens, a little moon in the dress
  of the holiday greets for half a minute. A click on the name of the holiday brings it
  back. All day the sky has the colours of the holiday, its weather and a visitor now and
  then, such as the sleigh under the northern lights. Remembrance Day stays quiet.
- **The friends of a planet dress up on five of them.** Cupid and a heart with wings on
  Valentine's Day, a leprechaun and a pot of gold on St. Patrick's Day, a rabbit on a carrot
  and a painted egg at Easter, a little witch and a pumpkin at Halloween, Santa and a gift
  at Christmas. After the holiday the friend that the child chose is back. At Christmas,
  firs with lights grow round the mountains of a planet.
- **Astronauts in real spacewalk suits.** One waves, one drifts, and one in orange flies on
  its backpack. A planet keeps the same astronaut.
- **Every planet gets its moment.** The wall glides to a new planet, and the child's lines
  are painted one after the other. When nobody launches, the wall visits every planet in
  turn and says whose it is. The manager can turn off **Visit each planet**.
- **Two ways a drawing can lie on a planet.** With **Like the drawing** the room sees it
  from the front, as the child painted it. **Classic** wraps it round the planet, as before.
  A new room starts with the first one, and a room that saved its settings keeps its look.
- **Calm sky** slows the wall, **Clean wall** hides the names and messages, and **Night
  sky** is a theme without decorations. Calm sky is on in a new room. The wall also moves
  less when the computer asks for reduced motion.
- A small shuttle follows the mouse on the wall.

For the adults:

- **A calendar for the holidays.** Each one begins days before, so that the children see it:
  Christmas on December 1, Halloween on October 15, Easter two weeks early. The Sky tab
  shows the dates, what is on the wall now, and what comes next. The holidays follow the
  province of the room.
- **A sky for one day.** **Today only** dresses the wall for a birthday, or for any other
  day, with a few words of the adult. At midnight the wall goes on as before, and the words
  are forgotten.
- **A Windows room without Ubuntu and Docker.** `KidsGalaxyServer-Setup.exe` installs the
  whole room. The Start menu and a planet beside the clock open the setup page, the wall and
  the manager page, and they start and stop the room. There is a guide in
  [English](docs/user/en/windows.md) and in [French](docs/user/fr/windows.md).
- **A setup page on the room computer.** Five steps in English or French: the name, the time
  zone and the province of the room, its network, the manager tablet, and the kid tablets.
- **The manager tools on the room computer.** A page behind a PIN prints, saves for 3D
  printing and removes planets, erases the names, chooses the sky, shows the room health and
  links tablets. It exists only on that computer.
- **A new tablet gets everything by QR code**: the Wi-Fi, the app and the link to the room.
  It needs no cable and no Internet. Every tablet gets an ID card of its own. It can be
  removed, linked again, or taken to another room. Lock mode still needs a cable and an
  erased tablet.
- The manager tablet has a **Health** tab for the server, the wall and the tablets, and a
  **Tablets** tab.
- Both apps also run on Android phones.
- Tablets find the room by its name, `kids-galaxy.local`, also after the router gave it
  another address.
- `bash scripts/install_room.sh` or `scripts/windows/kids-galaxy-install.ps1` installs or
  repairs a room with one line. The server is published as
  `ghcr.io/leon-barriault/kids-galaxy-projector`.

### Changed

- **The kid tablet looks like the wall.** Shapes and friends are pictures of the real
  things, made by the wall. The planet is large, round and lit while a child paints it, and
  it leaves over the top of the tablet at the launch. The tools are within reach of a thumb,
  every button is at least 48 dp, and Clear asks first.
- **The manager tablet looks like the wall too.** It shows the planets and the themes as
  pictures, with the words of the manager page. It looks at the room by itself every 4
  seconds, so it has no Refresh button.
- **Every planet is large and always on the wall.** Twelve planets share three orbits. At
  1080p a planet is never smaller than 75 pixels (most were 24 to 43), and none leaves the
  wall during its turn.
- **A sky worth looking at.** The sun has a moving surface. Behind it stands a Milky Way with
  clouds of dust, and stars of many sizes and colours. The moon has craters, the satellite
  has gold foil, and comets have two tails.
- **Brush strokes are clean from close by**, and as thick on the wall as on the tablet. A
  drawing keeps its place when the tablet is turned.
- **The wall writes in the room's own letters.** The newest planet is named at the bottom
  left, and the words leave after 30 seconds. The manager can choose another time.
- **The wall is smoother.** On a laptop with Intel Iris Xe graphics, twelve planets at
  1920 × 1080 stayed at 60 pictures a second. That was measured before the holiday skies.
  The longest pause when a drawing arrives went from about 1.3 s to 0.3 s. A computer that
  cannot keep up draws the wall with fewer pixels, and the words stay sharp.
- **The printed day card is easy to read from the table.** The steps have numbers, and the
  checks have boxes to tick.
- The folder of the server, its service and its image are named `houston` and
  `kids-galaxy-houston` instead of `pi-server`. The room scripts bring the planets, the
  settings and the ID cards along.
- Release builds of the apps stop when the address, the certificate password or the signing
  key is missing. `bash scripts/build_tablets.sh --share` builds both without an ID card,
  for the QR code.

### Fixed

- Every friend is whole on the printed card. One could stand in front of the drawing, or be
  hidden behind the planet.
- The picture of a planet is whole and in the middle, also on a screen that Windows enlarges.
- Holidays follow the clock and the province of the room, and change at midnight without a
  reload.
- Several tablets can launch at the same moment, and a drawing made during several minutes
  is no longer refused.
- A planet launched at the moment when the wall reads the gallery stays on the wall. One
  that was just removed no longer comes back.
- When the newest planet leaves the wall, its name leaves with it. A wall without planets
  says that it waits for one.
- Tablets find the room when its Wi-Fi joins late, or when the router changes the address.
- "Before you leave" and the safety copy only remove words that children typed. A planet
  called "moon" took the moon away from every other planet.
- The pictures of deleted planets are deleted too.
- An open wall loads itself again after an update. It could keep the old program.
- The wall gives back all the memory of a planet that left. Before, it kept its textures.
- After the browser lost the graphics card for a moment, the planets keep their light.
- A room without Internet starts again. The line that repairs a room built the program every
  time, and that needs the Internet.
- An update that cannot be built changes nothing, and an Ubuntu room uses the new rules of
  the tablet door at once.
- Setup works from any Linux account and refuses `sudo`. The room check sees every card and
  cancel list, and says a month before a tablet stops.
- After a power cut, Chrome no longer covers the wall with "Restore pages?". The wall opens
  in Microsoft Edge when there is no Chrome.
- The Linux hotspot script finds the Wi-Fi card, and keeps the old hotspot when there is none.
- The projector no longer gets an error 500 when a planet is removed while the wall loads
  its picture.

### Security

- Authorization is on unless a bench opts out with `INSECURE_DEV=1` or
  `AUTHORIZATION_ENABLED=false`. Bench Compose binds to the computer itself, and
  `make pi-up` starts the gateway that checks the ID cards.
- `/uploads` needs the projector or the manager role. Logs keep the number of a planet, and
  not the name that a child typed.
- Request bodies are capped before they are read. Planet files are written in one piece.
- Safety copies are encrypted. A restore checks the checksum and refuses links.
- Certificate scripts keep passwords off the process list. The Windows firewall opens the
  ports of the room to the local network only.
- A new tablet checks the room before it trusts it, and its linking code works once. A
  removed tablet is refused at once, by the server and by the gateway.
- A phone without an ID card reaches one thing at the tablet door: the app, over a link that
  closes after 10 minutes. That app holds no ID card, and no log shows the code. See
  [ADR 0009](docs/decisions/0009-apps-over-a-plain-link.md).

### For people who change the code

- The project works with [AI-DLC](AI-DLC.md): a short branch, a pull request to `main`, and
  Léon's approval. See [ADR 0004](docs/decisions/0004-adopt-ai-dlc.md).
- A merge to `main` publishes the server image as `latest`, and the Windows installer that
  passed its test at one fixed address. A tag keeps its own copy of both.
- The long checks of the wall play at night, before a version, and with a button. A pull
  request takes one quick look ([ADR 0007](docs/decisions/0007-long-wall-checks-at-night.md)).
- GitHub Actions run with read permissions and pinned versions. pip-audit looks at the
  Python packages, and Dependabot groups its updates by ecosystem.
- `make version` checks that every part has the number of the newest version in this file.

## [1.3.0] - 2026-11-04

Components: kid tablet 1.2.0 (versionCode 3), manager tablet 1.2.0
(versionCode 9), server 1.7.0.

Physical release validation is still open in
[docs/release-readiness.md](docs/release-readiness.md). Run that checklist on
the real tablets, gateway and projector before a room is updated to this tag.

### Added

- English and Canadian French on the kid tablet, the manager tablet, the
  server API, the projector page and the print sheets. A persisted language
  toggle, `Accept-Language` on tablet calls, and a `make i18n` parity gate
  in CI.
- Plain-language room guides for parents, teachers and daycare staff in both
  languages, including the guides for the Windows travel-router room.
- The production room procedure and the kid-tablet lock. The device-owner
  kid tablet enters Lock Task and hides the system bars itself.
- One tablet address for daycares and the live WSL PC.
- An adult gate on the kid tablet. Changing the language or the galaxy now
  takes a press-and-hold and a two-digit sum.
- **Before you leave** on the manager tablet clears planet names between
  daycares, and USB backups leave the names out.
- Canadian holiday themes and seasonal visuals.
- `bash scripts/setup_room.sh` and `scripts/build_tablets.sh` for room setup.
- CI: connection checks on `develop`, Windows script lint, the projector
  rendering-maths suite, and a `ruff format` check.

### Changed

- A secure room allows no cross-origin reads by default. `ALLOWED_ORIGINS`
  still overrides.
- Licensing is source-available with commercial terms.
- Kid launch, discovery and probe failures are message codes mapped to string
  resources.
- The device-admin receiver no longer requests wipe, password reset or login
  watching.
- Field deployment docs point at the nginx mTLS gateway for role checks.
  Release builds reject cleartext.
- AGENTS.md and the production-room decision record state that exports
  require the manager role, as the code does.

### Fixed

- The projector wall reconnects its live stream after a server restart.
- PDF planet renders are optically centred, unclipped and on Letter paper.
- Projector snapshots are regenerated and safely framed.
- Preview, print and PDF exports no longer pass an image-mode argument that
  Pillow 13 removes.
- Projector page and celebration copy that skipped the English/French
  catalog.
- The print footer that described the server as a Pi.
- Raw exception text in responses to a rejected projector snapshot.
- A relief-geometry test that had gone stale outside CI.

[1.7.0]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.4.1...v1.5.0
[1.4.1]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/Leon-Barriault/kids-galaxy-projector/compare/v1.2.1...v1.3.0
