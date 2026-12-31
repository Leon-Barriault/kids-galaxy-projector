# Unreleased

Work merged to `main` and not yet tagged.
Keep this file in [Keep a Changelog](https://keepachangelog.com/) form.
Move a version section into [CHANGELOG.md](CHANGELOG.md) when `vX.Y.Z` is
tagged on `main`, then leave a fresh `Unreleased` heading behind.

## Unreleased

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
