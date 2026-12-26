# Intent

- Date: 2026-12-26
- Profile: bugfix
- Author: Dev Team, from a full review of `main` at `b57a9b2`

## Problem

Léon asked for a review of the code, for traps to be removed, and for
installation and daily use to get easier. The review reproduced defects that
stop a room, lose a launch, or keep a child's data longer than promised:

1. At a daycare without internet, the repair line of the guides fails, because
   it rebuilds the image.
2. QR linking does not work on Ubuntu 22.04, which the guides install. Setup
   says the room is ready.
3. Launches fail when several tablets send at the same moment. With 5 tablets on
   a full sky, 12 to 22 launches out of 200 failed.
4. A drawing made during several minutes is refused, and the child cannot know
   why.
5. "Before you leave" can change the style of other planets, and pictures of
   deleted planets stay on the computer.
6. Cards and lists that lock tablets out expire without a warning.

## Users

Educators who start the room, children who launch, and the helper who updates
the galaxy computer.

## Outcome

A room starts, restarts, updates, and is restored without internet surprises. A
launch is not lost. What a child typed or drew is gone when the manager removes
it. Nothing expires without a warning.

## In scope

- Room scripts on Linux and Windows, the QR signer, discovery, storage, the
  upload path, and the projector page
- Checks for each of them, in CI

## Out of scope

- The look of the apps, installing the apps from a QR code, and a manager page
  on the computer. They are features and have their own intents.
- Android code. Findings there are listed in the pull request.

## Constraints

- Local network only
- mTLS and role checks in secure deployments
- English and French parity for user-facing text
- Existing quality gates stay in force
- Finished planets keep their look

## Open questions

- None for this Bolt.

## Specialist notes

### Product and UX

Messages of the scripts say what happened, that the planets are safe, and the
one line to paste next.

### Security

The program runs as the owner of `state/` and never as a fixed number. The
signer keeps its key on the host. A tablet may send 3 MiB of drawing data
instead of 1 MiB. The gateway limit stays at 6 MB.

### Architecture and code quality

Domain and application stay framework-free. The surface builder was compared
with the old one in Chrome, byte for byte.
