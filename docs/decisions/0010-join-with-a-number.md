# A new tablet finds the room, and an adult compares a number

Status: accepted
Date: 2026-12-30

## Context

A new tablet needed three codes: the Wi-Fi, the app and the link. Léon asked whether the app
could join the galaxy by itself. The app already finds the room on the network. But a new
tablet knows nothing about the room, and anybody on the Wi-Fi can answer.

## Decision

1. The app looks for the room and asks to join: `POST /api/join`. It sends its key and the
   hash of a random word. The room answers with a word of its own. The tablet then shows its
   word.
2. Both work out six digits from the room's certificate, the tablet's key and both words. The
   manager page or the manager app shows them, and the tablet too. An adult compares them and chooses Allow.
3. The tablet can ask only while "Add a tablet" is open for its kind, and 15 seconds longer.
   Four questions at most wait at the same time, for three minutes at most.
4. Allow makes a card in the same way as a QR code does. The rules for the first manager
   tablet stay as they were.
5. The QR code stays, for a network that hides the room and for older apps.

Because the tablet promises its word first, somebody in between cannot try words until both
numbers match. One try has a chance of one in a million, and the adult sees each one.

## What this does not protect

An adult who presses Allow without comparing lets in whoever asks. The tablet learns that it
was allowed from the room it found, so a false room could say so too. Whoever can do that can
also replace the app on its way ([ADR 0009](0009-apps-over-a-plain-link.md)), and the Wi-Fi
password stands before both.

## Alternatives

- **Join without a question.** Any device on the Wi-Fi could send drawings to the wall.
- **Put the linking code into the link of the app.** That link is a plain one, and its reader
  would get a card.

## Later

Since version 1.7.0 the manager app shows the number too, over the same routes. Each kind of
tablet has a door of its own, so two adults can add a kid tablet and a manager tablet at once.
