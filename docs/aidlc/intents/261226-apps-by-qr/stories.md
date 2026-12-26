# Stories

Intent: 261226-apps-by-qr

## Story 1: the app without a cable

As the adult who prepares the room
I can scan a code with a phone or a tablet and get the right app
so that I do not need a cable, developer options or a command.

### Acceptance criteria

1. The room computer and the manager tablet show a Wi-Fi code and an app code
   for the role that was chosen. The wall never shows either one.
2. The page opens without Internet and names the app, its version and its size.
3. The file on the phone is byte for byte the signed file on the computer.
4. The page explains, in the phone's language, how to allow the installation and
   what to scan next.
5. On an iPhone the page says that an Android device is needed.
6. When an app file is missing on the computer, the screen says how to add it.

### English and French copy

- New texts on the setup page, the manager app, the manager page and the phone
  page
- Guides: `install`, `kid-tablet` and `quick-start`

## Story 2: the door closes by itself

As the owner of the room
I can be sure that the link is gone after use
so that nothing stays open.

### Acceptance criteria

1. The link works for 10 minutes, or until someone taps "Stop sharing".
2. A closed, wrong or old link shows one friendly page and no file.
3. At most two links are open at the same time, one for each app.
4. After a restart of the server, no link is open.
5. Every plain request that is not a download link gets 404.
6. The log shows that a link was opened, used and closed, without the code.

### English and French copy

- "This link is closed" / « Ce lien est fermé »

## Story 3: a new kid tablet from its welcome screen

As the adult who prepares the room
I can scan one code on the welcome screen of a wiped tablet
so that it joins the Wi-Fi, gets the app, locks itself and links to the room.

### Acceptance criteria

1. After the scan, no cable, no account and no Internet are needed.
2. Android refuses the app when its signature is not the expected one.
3. At the end the kid app is on the screen, lock mode is on, and the tablet is
   in the manager's list.
4. The linking code inside works once and for 15 minutes at most.
5. If anything fails, the tablet can be wiped and the cable way still works.

### English and French copy

- Six taps on the welcome screen, with a picture, in both languages
