# Stories

Intent: 261228-windows-server-installer

The server folder is `houston/`. The former path was `pi-server/`. Stories
below say Houston for the Windows product.

## Story 1: Houston starts on Windows

Priority: Phase 1, must have.

As the adult who develops or benches the room
I can run the Houston unit tests and start the server on Windows
so that native support does not rot between installer phases.

### Acceptance criteria

1. Houston unit tests pass on Windows and on Linux.
2. File locks work without `fcntl` on Windows, and still use `flock` on POSIX.
3. POSIX still applies `umask(0o077)` and owner-only modes on secrets.
4. Windows permission helpers do not crash when Unix modes are missing.
5. Settings accept `%ProgramData%\KidsGalaxy\` style paths.
6. OpenSSL config paths use forward slashes.
7. Certificate index dates do not call GNU `date`.
8. CI runs the unit suite on `windows-latest`.

### English and French copy

- README, DEVELOPMENT, ARCHITECTURE, UNRELEASED: native Windows bench notes.

## Story 2: install Houston without Docker

Priority: Phase 2. Status: merged in pull request 116.

As the adult at a Windows room PC
I can run `KidsGalaxyServer-Setup.exe`
so that I do not install Docker Desktop or WSL2.

### Acceptance criteria

1. The installer writes program files to `C:\Program Files\Kids Galaxy\Houston\`.
2. Uploads, state, certs, and config live in `%ProgramData%\KidsGalaxy\`.
3. A WinSW service starts Houston after reboot.
4. A Private-profile firewall rule is added, and uninstall removes it.
5. mDNS advertises the same room names as the Linux deployment.
6. Docker Desktop is not required.

### English and French copy

- Installer UI, Start Menu names, and the install guides.

## Story 3: first-run wizard

Priority: Phase 3. Status: merged in pull request 115.

As the adult at the Windows PC
I can finish a five-step wizard on `http://127.0.0.1:8000/setup`
so that language, network, and tablets are ready before children arrive.

### Acceptance criteria

1. Step 1 sets EN or Québec FR, system name, timezone, and Calm sky.
2. Step 2 detects LAN IPv4, checks Private firewall and mDNS, and records
   Home Wi-Fi or Room mTLS with certificate expiry. (Since the
   [review](../261229-windows-room-review/intent.md): which Wi-Fi the tablets use.
   Both keep the tablet cards.)
3. Step 3 shows a manager QR, a typed LAN address, and live join status.
4. Step 4 shows kid QR codes, a live connected count, and Open Projector Wall.
5. Step 5 shows health, certificate expiry, and Start Menu / tray controls.
6. `/setup` still answers only on the computer itself.
7. Every wizard string exists in English and Québec French.

### English and French copy

- All wizard strings and the setup guides.

## Story 4: daily Windows controls

Priority: Phase 4. Status: merged in pull requests 117 and 119. The checklist on a real
Windows PC (criterion 3) is still open.

As the adult
I can start, stop, and open Houston from the Start Menu or the tray
so that a room day does not need a terminal.

### Acceptance criteria

1. Start Menu shortcuts open the wall, the manager page, and the wizard.
2. Tray or service controls start and stop Houston without leaving a stale
   projector stream.
3. A field checklist on a real Windows PC is recorded before a room tag.
4. Optional WebView2 hosts the same loopback `/setup` page.
5. An upgrade keeps `%ProgramData%\KidsGalaxy\` room data and mTLS cards.
6. Uninstall removes the services and the Private firewall rules, and keeps
   room data.
7. A tagged release publishes `KidsGalaxyServer-Setup.exe` and its SHA-256
   checksum. Signing stays optional.

### English and French copy

- Shortcut names and the daily / troubleshooting guides.
