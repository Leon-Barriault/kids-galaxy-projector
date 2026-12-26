# Intent: get the app from a QR code

- Date: 2026-12-26
- Profile: feature
- Author: Dev Team, from Léon's request

## Problem

Linking a tablet to the room already works with a QR code. Getting the app onto
the tablet does not: it still needs a cable, developer options and a command on
the computer. Léon asked for a temporary link that a tablet or a phone opens by
scanning a code, without Internet, and that disappears after a while.

The proposed screens are [at the end of this page](#screens).

## Users

The adult who prepares the room, often alone and shortly before children arrive.

## Outcome

- A phone or a tablet already in use gets the kid or the manager app by
  scanning a code on the room computer or on the manager tablet.
- A new or wiped kid tablet is ready from its welcome screen with one code:
  Wi-Fi, app, lock mode and link to the room.
- The link closes by itself.

## In scope

- A download link that works for 10 minutes, can be stopped at any moment, and
  is never shown on the wall.
- A page on the phone, in English and French, that explains the next taps.
- The welcome-screen code for kid tablets.
- A folder on the room computer for the two signed app files.

## Out of scope

- iPhone and iPad. They cannot install these apps.
- Updating an installed app from the link. This can follow later.
- The Play Store and paid device management.

## Constraints

- No Internet in the room.
- No card and no linking code travels over the download link. ADR 0005 stays as
  it is: the link to the room is made over the room's own secure connection.
- No new open port. The Windows computer opens 8443 and 5353 only.

## What was checked before writing this plan

- **The tablet port can also answer the download link.** A phone does not know
  the room's own certificate, so the page must be a plain link. nginx can answer
  a plain request on its secure port (`error_page 497`). Tried with nginx 1.24:
  the file under `/get/` arrives intact, everything else gets 404, sending data
  is refused. No new Windows rule is needed.
- **Chrome does not warn for a plain link to a local address.** Its warning for
  sites without HTTPS covers public sites.
- **Google changes the rules in 2027.** Android will ask that apps installed
  outside the Play Store come from a registered developer, in steps from
  January 2027. Installing with a cable is not affected. Two accounts exist:
  - The free one covers up to 50 devices. Each device must first be authorised
    with a code or a link and a consent on the device. Google does not say
    whether that step needs Internet. Plan for "once, before the event".
  - The full one costs 25 US dollars and asks for proof of identity. It is made
    for wide distribution.
- Sources: [Google's timeline](https://developer.android.com/blog/posts/android-developer-verification-2027),
  [Google's questions and answers](https://developer.android.com/developer-verification/guides/faq),
  [the free account](https://developer.android.com/developer-verification/guides/limited-distribution),
  [offline setup of managed tablets](https://developer.android.com/work/versions/android-13).
- **Not checked yet:** a real tablet. How a tablet without Internet behaves
  after that change is not documented.

## Open questions for Léon

1. **Google account.** Once the rule reaches Canada, the download link needs a
   registered developer account in your name. Proposed: test with the free one
   in B1, and take the full one if authorising each tablet is a burden. Without
   an account, the cable stays the safe way.
2. **A tablet to test with.** The welcome-screen code needs a tablet that can be
   wiped. Which model and Android version do you have?
3. **A plain link.** Someone already on the room's Wi-Fi who attacks it could
   replace the file while it is downloaded. The Wi-Fi password and the 10
   minutes keep this small. The welcome-screen code does not have this
   weakness, because Android checks the app's signature itself. Is this
   acceptable for phones and the manager tablet?

## Specialist notes

### Product and UX

- Two codes in a fixed order: first the Wi-Fi, then the app. Phones often leave
  a Wi-Fi without Internet, so the page says "Stay connected".
- After the installation, the app asks for the linking code it already knows.

### Security

- The code in the link has at least 128 random bits. Only its hash is stored.
- The apps on offer hold no card. Without a linking code they cannot reach the
  room.

### Architecture and code quality

- The server lists and serves two files from one read-only folder. Names are
  fixed, so no path comes from the request.
- An ADR records the plain link and its limits.

## Screens

These are drawings: no code exists for them yet. The codes in them open nothing.

| Room computer: a tablet or phone in use | Room computer: a new or wiped kid tablet |
|---|---|
| ![Three steps with codes: join the Wi-Fi, get the app, link it to the room](screens/add-tablet.jpg) | ![One code for the Wi-Fi, the app, lock mode and the link](screens/add-tablet-new.jpg) |

| The page on the phone |
|---|
| <img src="screens/phone-page.jpg" width="300" alt="A page with a download button, the next three taps and the time left"> |
