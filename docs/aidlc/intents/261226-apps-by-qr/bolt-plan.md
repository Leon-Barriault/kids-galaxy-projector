# Bolt plan

Intent: 261226-apps-by-qr
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 1 | `experiment/app-by-qr` | A tablet in Léon's hands, with and without Internet |
| B2 | U2, U3 | 1 | `feat/app-download-links`, then `feat/app-links-manager-tablet` | Server tests; gateway test with the real nginx files; page checks; Android tests |
| B3 | U4 | 1 | `feat/welcome-screen-code` | Android tests; a wiped tablet, three times in a row |

Sizes are building time. They do not include CI, or Léon's checks in the room.

### Change on 2026-12-29: B2 comes first

B1 needs a tablet that may be wiped, and there is none yet. The download link does
not depend on it: any Android phone that is already in use can try the real thing.
So B2 is built first, in two pull requests: the room computer, then the manager
tablet. B1 now tries the welcome-screen code only, and B3 still waits for its result.

### Change on 2026-12-30: B4, the apps come with the room

A new room had nothing behind the second code. GitHub now signs both apps, and the installer
brings them. Verification: the Windows test installs a room and downloads both apps through
the tablet door.

### Change on 2026-12-30: B5, join with a number

Two codes and one press instead of three codes. The app finds the room, both screens show a
number, and the adult chooses Allow. First the pages of the computer, then the manager tablet.

## Bolt B1

### Goal

Know what a real tablet accepts before building screens around it.

### Acceptance criteria covered

1. None yet. The result decides what B3 contains.

### Demo for Léon

One wiped tablet that got the app from its welcome screen, or a clear reason why it
cannot.

## Bolt B2

### Demo for Léon

His own Android phone gets the kid app from the code on the computer, and finds the
link closed afterwards.

### Verification commands

```bash
make verify
bash scripts/check_room_scripts.sh
python3 scripts/check_setup_page.py
python3 scripts/check_manager_page.py
```

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
