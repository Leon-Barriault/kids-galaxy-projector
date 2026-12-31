# The manager tools on the room computer

Status: accepted
Date: 2026-12-26

## Context

The manager tools existed only in the Android app. The computer that runs the
room, and usually has the printer, could not remove a planet or print a card.

Two earlier decisions were in the way. The manager role came only from a tablet
card, checked by the gateway. Printing and the 3D file were for the manager app
only (owner decision, November 2026).

## Decision

1. The room computer serves a page at `http://127.0.0.1:8000/manager`. It
   answers only there. For a tablet, a phone or another computer it does not
   exist: the gateway and the server both return 404.
2. A PIN of 6 digits opens it. It is chosen on first use. After 5 wrong tries
   everyone waits 5 minutes, also after a restart. The page locks after 10
   minutes without use.
3. An open page gets the manager role for the routes the manager app uses. There
   is no second set of routes or rules.
4. Printing and the 3D file are allowed on this page. This changes the November
   decision. Léon approved it on December 26, 2026. The role check stays.
5. The wall page keeps the projector role. Loopback alone still gives nothing
   more.

## How a request gets the role

All of these must be true:

- It comes from the computer itself and not through the gateway.
- The address bar shows the computer (`127.0.0.1`, `localhost`). A foreign name
  that points here is refused.
- The browser says that the page itself is asking (`Sec-Fetch-Site`, or the
  same `Origin` in an older browser). Another site, or another program on
  another port, is refused.
- The cookie belongs to a page that the PIN opened less than 10 minutes ago.
  Scripts cannot read the cookie.

## What the PIN does not do

It keeps a child at the keyboard away from the tools. It does not protect the
room from someone who owns the computer: that person can read the files, and can
make the computer forget the PIN with `scripts/reset_manager_pin.sh`, or with
**Forget the manager PIN** in the Start menu of a Windows room.

The PIN is stored as a slow hash in `houston/state/manager-page.json`, readable
by its owner only. When that file is damaged the page stays closed until the
command is run.

## Alternatives

- **No PIN, because the computer is trusted.** Children use the keyboard while
  the adult is busy.
- **Give the wall page the manager role.** Every page on the computer could then
  empty the gallery.
- **Log in with the Windows account.** The browser runs in Windows and the server
  in Linux, and many rooms share one account.
