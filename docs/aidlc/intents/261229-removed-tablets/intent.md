# Intent: a tablet always finds its way back to a room

- Date: 2026-12-29
- Profile: bugfix
- Author: Dev Team, found during the work on [apps by QR code](../261226-apps-by-qr/intent.md)

## Problem

The manager tools promise that a removed tablet "can be linked again later with a
new QR code". The tablet itself does not know that it was removed, so nobody finds
the way back. Tried with the room's own gateway files and real cards:

1. The tablet door answers 400 with its own page to a card that was cancelled or
   that is too old. The apps wait for the 403 of the server. A child reads "That
   planet could not be sent. Check its style and try again!", an adult reads "The
   system server does not answer". The screen "This tablet is no longer linked"
   exists and never shows.
2. A manager tablet that is linked today has a card for one year. After that it
   is lost in the same way.
3. A kid tablet in lock mode refuses its own app the camera, and its settings stay
   closed. It could not read a new code even if it asked for one.
4. A linked tablet has no button to link it to another room, or to a room that was
   installed again. Erasing the app was the only way.
5. After an update, the tablet door of an Ubuntu room keeps its old rules until the
   computer restarts, so a correction of the door does not arrive.

## Users

The adult who prepares the room, and the children in front of a tablet that does
not work any more.

## Outcome

- A tablet whose link ended says so, at its start or at the next thing it asks, and
  one code links it again. This also works in lock mode.
- An adult can take a linked tablet to another room.
- Nothing changes for a tablet that is linked.

## In scope

- Both gateway files, both apps, the update script, the guides

## Out of scope

- Renewing a card by itself before it ends. It needs its own decision.

## Constraints

- A refused card never reaches the server.
- No check of the cards gets weaker.
- English and French together.

## Open questions

- None for this Bolt.

## Specialist notes

### Product and UX

The screens and their words exist already. Only the button for another room is new.
A child cannot reach it: in the drawing app it is behind the number question.

### Security

The answer changes, not the decision: nginx still refuses the card before anything
is passed on. A wrong date of the computer or an old cancel list is answered with
503, so nobody links tablets again for nothing. The camera of a locked tablet is
opened only by the screen that reads a code.

### Architecture and code quality

Both apps had the same lines for a tablet without a link. They now share one
component in the `connection` module, which has its own tests.
