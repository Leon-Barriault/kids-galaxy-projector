# Native Windows server and the loopback setup wizard

Status: accepted
Date: 2026-12-28

## Context

A room computer is often a Windows PC. Today that PC runs the galaxy through
WSL2 or Docker Desktop, then a PowerShell installer that still expects those
Linux pieces. Volunteers who only have Windows struggle with that stack.

Léon approved a native Windows path on 2026-12-28. The server lives in
`houston/`. The former repository path was `pi-server/`. This decision uses
**Houston** for the Windows product name.

The loopback pages `/setup` and `/manager` already answer only on the computer
itself. The wizard can grow from `/setup` without opening a new public door.

## Decision

1. The Windows bundle is native. Docker Desktop is not required.
   Inno Setup produces `KidsGalaxyServer-Setup.exe`.
2. The program files live under
   `C:\Program Files\Kids Galaxy\Houston\`.
   They include an embedded Python runtime, or a PyInstaller build of the
   same server. Mutable data (`uploads`, `state`, `certs`, config) lives in
   `%ProgramData%\KidsGalaxy\`.
3. A WinSW service named for Kids Galaxy Houston starts the server in the
   background. Uninstall stops the service and removes it.
4. The installer adds a Windows Firewall rule for the Private profile only.
   Uninstall removes that rule. Public and Domain profiles stay closed.
5. Tablets find the room with native `zeroconf` mDNS, the same
   `_kidsgalaxy._tcp` names the Linux room already advertises.
6. First-run configuration is a guided bilingual wizard (English and Québec
   French) on the existing loopback page `http://127.0.0.1:8000/setup`.
   An optional WebView2 window hosts that same page. If WebView2 is missing,
   the shortcut opens a browser. The page stays loopback-only.
   The window keeps its files in `%LOCALAPPDATA%\KidsGalaxySetup`, because nobody
   may write beside a program in Program Files. It opens four things and refuses the
   rest: the page itself, the wall and the manager page through the scripts of the
   Start menu, and the network settings of Windows. (Added on 2026-12-29.)
7. The wizard steps are:
   1. Language and system basics (EN/FR, system name, timezone, Calm sky).
   2. Network and security check (LAN IPv4, Private firewall, mDNS, Home
      Wi-Fi or Room mTLS, certificate expiry).
   3. Join the manager tablet (QR, typed LAN address, live status).
   4. Join kid tablets (QR, live connected count, Open Projector Wall).
   5. Ready screen (health, certificate expiry, Start Menu and tray).
8. Secure rooms keep mTLS. The Windows path does not weaken the role check,
   the gateway, or certificate handling. The network step asks which Wi-Fi the
   tablets use, the one of the room or the one of a home. Both keep mTLS.
   (Changed on 2026-12-29. This point first promised a home without mTLS. It was
   never built, and tablet cards by QR code made it needless.)
9. Rollout is four phases:
   - Phase 1: Houston runs on Windows. File locks, permission helpers,
     OpenSSL paths, and unit tests stay green on `windows-latest`.
   - Phase 2: Inno Setup bundle, WinSW service, Private firewall rule,
     Program Files / ProgramData layout.
   - Phase 3: the five-step `/setup` wizard, English and French.
   - Phase 4: tray / Start Menu controls, optional WebView2 host, field
     checklist on a real Windows room PC. An upgrade keeps ProgramData.
     A tagged release publishes the setup file and its SHA-256 checksum.
     Since 2026-12-29 a merge to `main` does the same in the pre-release
     `windows-installer`. Since 1.4.0 the README offers the newest version first,
     and that build second. Neither address changes with a version.

## Security posture

- The firewall rule is Private-network only. It is not a Public-profile hole.
- `%ProgramData%\KidsGalaxy\` is writable by the service account. Secrets
  (CA keys, PKCS#12 passwords, manager PIN, setup secret) stay owner-only.
  POSIX keeps `umask(0o077)`, `flock`, and atomic replace. Windows uses a
  matching exclusive lock. The installer keeps `certs`, `state`, and `config`
  readable by SYSTEM and Administrators only.
- Certificate bootstrap still calls OpenSSL. Paths written into OpenSSL
  config files use forward slashes so Windows backslashes are not eaten as
  escapes.
- `/setup` and `/manager` stay loopback-only. The tablet gateway still
  derives `kid` / `manager` from the verified client certificate.
- Uninstall removes the service and the Private firewall rule. It does not
  silently leave a listener on a public profile.
- Setup refuses to go on while another program holds port 8000 or 8443, and checks
  that the server that answers is the one it installed. An older room in Ubuntu or
  Docker can otherwise answer in its place. (Added on 2026-12-29.)

## Alternatives

- **Docker Desktop wrapper.** Familiar to the current Windows scripts, but
  Docker Desktop is heavy, licensed for some rooms, and still needs WSL2.
  Léon chose a native bundle instead.
- **Keep WSL2 as the only Windows path.** That works for a developer PC and
  fails for a volunteer who should not install Ubuntu.
- **A new setup HTTP port.** `/setup` is already loopback-only. A second
  door would need its own lock.
- **Weaken mTLS so Windows tablets can join with HTTP.** That would undo
  the field security model. A room on the Wi-Fi of a home keeps the cards too.

## Consequences

- Linux and Docker rooms keep the current path. The Windows bundle is an
  extra way to run the same server.
- Phase 1 does not ship the installer or the wizard. It makes Houston able
  to start, lock files, and pass unit tests on Windows.
- Documentation names Houston for the Windows install and for the
  `houston/` source folder.
- English and Québec French stay in step for every user-facing string the
  wizard will add.
- The Windows setup file is unsigned until a room holds a code-signing
  certificate. Volunteers compare the SHA-256 checksum. SmartScreen may
  warn on an unsigned file.
- Léon still walks the field checklist on a real Windows room PC before a
  room is updated to a tag. CI cannot prove HDMI, tablet join, or SmartScreen
  on that PC.
