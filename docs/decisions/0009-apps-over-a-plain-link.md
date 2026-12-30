# The apps travel over a plain link that closes by itself

Status: accepted
Date: 2026-12-29

## Context

Linking a tablet to the room works with a QR code ([ADR 0005](0005-qr-tablet-enrollment.md)).
Getting the app onto the tablet still needed a cable, developer options and a
command. The room has no Internet, so the Play Store cannot help.

A new phone or tablet does not know the certificate that this room made for
itself. Its browser would show a full-page warning for `https://`, and an adult
must not learn to press on. Léon approved the plan with a plain link on
2026-12-26: [261226-apps-by-qr](../aidlc/intents/261226-apps-by-qr/intent.md).

## Decision

1. An adult opens a link for one app: on the manager page or a manager tablet
   with the manager role, or on the setup page with the setup code. A QR code
   shows it. The wall never does.
2. The link is `http://<address>:8443/get/<code>`. It uses the port of the
   tablets, because a room opens no other one. nginx answers a plain request
   there through `error_page 497`. It passes on `GET` and `HEAD` for
   `/get/<code>` and the one file below it. Every other plain request gets 404.
   Over TLS the link does not exist.
3. The code has 128 random bits. The server keeps its hash, in memory only. There
   is one link for each app at most. It closes after 10 minutes, with "Stop
   sharing", when the page that shows it is left, and when the server stops.
4. The server reads one folder: `houston/apps`, or
   `%ProgramData%\KidsGalaxy\apps`. Only an administrator writes there, and a
   container sees it read-only. A file is known by the package name inside it.
   Nothing in a request names a file.
5. A file that holds an ID card, is not signed, or is a test version is not
   shared. The page says why.
6. The page on the phone is one answer with everything in it. Its content policy
   lets the browser run that page's own script and nothing else.
7. The access logs, the server's log and the health page never show the code.
8. The Wi-Fi of the room is typed once. It is kept in `state/room-wifi.json`,
   readable by its owner only, and appears in a QR code for adults.

## What this does not protect

Someone who already is on the Wi-Fi of the room, and who can stand between a
phone and the computer, could replace the file on its way. The Wi-Fi password and
the 10 minutes keep that small. Android also refuses an update of an installed
app when its signature changed. The code for a wiped tablet, a later part of the
same intent, lets Android check the file itself.

The app that travels holds no card. Without a linking code it cannot reach the
room.

## What changes in 2027

Android will ask that an app from outside the Play Store comes from a registered
developer, in steps from January 2027. An app that is installed with a cable is
not affected. The dates and the two kinds of accounts are in the
[intent](../aidlc/intents/261226-apps-by-qr/intent.md).

## Alternatives

- **A second port with plain HTTP.** One more hole in every firewall, and a rule
  that rooms already installed do not have.
- **HTTPS with the room's own certificate.** The browser warns with a full page,
  on the first contact with the room.
- **`kids-galaxy.local` in the link.** Older Android versions cannot look it up.
- **Leave the apps out of the installer.** This was the decision until 1.4.0, to keep the
  key of the owner away from GitHub. See the change below.

## Change on 2026-12-30: the apps come with the room

A room installed with 1.4.0 had no app to give, and asked for Ubuntu and Android Studio.
Léon reported it and approved a key for the project: "make the key and build version
1.4.1".

- GitHub signs both apps with that key, on `main` and for version tags only. The key is an
  encrypted secret. A pull request never gets it.
- The Windows installer carries the apps. An Ubuntu room fetches them from the page of its
  version and compares their checksums.
- The apps are public, as their source is. They hold no card, so they reach no room without
  a linking code. The link of a room keeps its limits.
- Whoever can push to `main` could have an app signed. Before, only the owner could.
