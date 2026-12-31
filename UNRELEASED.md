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

### Fixed

- A tablet that was linked with a QR code could not talk to the room afterwards: "The system
  server does not answer". Its key was not allowed to open a secure connection. A tablet
  linked by an older app shows the linking screen again. Link it once more.
