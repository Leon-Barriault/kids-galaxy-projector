# Unreleased

Work merged to `main` and not yet tagged.
Keep this file in [Keep a Changelog](https://keepachangelog.com/) form.
Move a version section into [CHANGELOG.md](CHANGELOG.md) when `vX.Y.Z` is
tagged on `main`, then leave a fresh `Unreleased` heading behind.

## Unreleased

### Added

- A new tablet no longer needs the third code. Its app finds the room by itself and shows a
  number. The manager page and the setup page show the same number, and an adult chooses
  Allow. The QR code stays for a tablet that finds nothing
  ([ADR 0010](docs/decisions/0010-join-with-a-number.md)).
- The uninstaller asks whether to erase the room too: its planets, settings and tablets. A new
  installation that finds an old room asks whether to keep it.
- The list of tablets shows manager tablets and kid tablets apart, and when each was last
  opened. The removed ones can be cleared from it. Their cards stay refused.

### Changed

- The computer of the room can remove the last manager tablet.
- A removed tablet can come back with a number too, without a QR code.

### Fixed

- A tablet that was linked with a QR code could not talk to the room afterwards: "The system
  server does not answer". Its key was not allowed to open a secure connection. A tablet
  linked by an older app shows the linking screen again. Link it once more.
