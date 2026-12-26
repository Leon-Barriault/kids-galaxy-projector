# Intent: the manager tools on the room computer

- Date: 2026-12-26
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

The manager tools exist only as an Android app. Without a manager tablet at
hand, the adult cannot remove a planet, change the sky, print a card or add a
tablet, although the computer that runs everything is right there.

The proposed screens are [at the end of this page](#screens).

## Users

The adult at the room computer.

## Outcome

The room computer opens a "Manager" page in its own browser, with the same tools
as the tablet. Nothing has to be installed.

## In scope

- Planets: see, remove, print, save the STL, remove the names, clear the wall.
- Sky: themes, activity, planet look, calm sky, clean wall, wall language.
- Room health, and tablets: add, remove, link again.
- A PIN, a session that locks itself, English and French.
- A shortcut next to the one that opens the wall.

## Out of scope

- Opening the page from another computer, a phone or the Internet.
- Replacing the manager tablet. Both work at the same time.
- Starting, stopping or updating the server from the page.

## Constraints

- The page answers only on the computer itself, like `/setup`. The gateway
  returns 404 for it.
- The projector page keeps its small set of rights. The manager rights belong to
  the unlocked session, not to every page on the computer.
- No personal data on the wall.

## Answered questions

Léon approved the three proposals on 2026-12-26.

1. **Print and STL.** The project had decided that only the manager app can
   print and export. The computer is usually the one with the printer, so both
   are allowed on this page. See
   [ADR 0006](../../../decisions/0006-manager-page.md).
2. **PIN.** A PIN of 6 digits, chosen on first use. 5 tries, then a wait of 5
   minutes, and a lock after 10 minutes without use.
3. **Forgotten PIN.** One command on the computer resets it.

## Specialist notes

### Product and UX

- If the computer shows the same picture on both screens ("Duplicate"), this
  page would appear on the wall. The page notices this in Edge and Chrome and
  asks for "Extend" before it shows a name.
- "Second screen only" leaves no screen for the page. The guide says so.

### Security

- The session cookie is not readable by scripts, is never sent from another
  site, and ends with the lock. The server also checks the address the page was
  opened with, so another web page cannot use it.
- The PIN is stored as a slow hash next to the other room state.

### Architecture and code quality

- The page uses the routes the manager app uses today. No second set of rules.
- Plain HTML and JavaScript from the room, like the wall and the setup page.

## Screens

These are drawings: no code exists for them yet.

| The manager page | Locked |
|---|---|
| ![The planets as pictures, with print, 3D file and remove for the chosen one](screens/manager-page.jpg) | ![A page that asks for a six-digit PIN](screens/manager-page-lock.jpg) |
