# Bolt plan

Intent: 261226-apps-by-qr
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 1 | `experiment/app-by-qr` | A tablet in Léon's hands, with and without Internet |
| B2 | U2, U3 | 1 | `feat/app-download-links` | Server tests; gateway test with the real nginx image; page checks; Android tests |
| B3 | U4 | 1 | `feat/welcome-screen-code` | Android tests; a wiped tablet, three times in a row |

Sizes are building time. They do not include CI, or Léon's checks in the room.

## Bolt B1

### Goal

Know what a real tablet accepts before building screens around it.

### Acceptance criteria covered

1. None yet. The result decides what B2 and B3 contain.

### Demo for Léon

One tablet that got the app without a cable, or a clear reason why it cannot.

## Bolt B2

### Verification commands

```bash
make verify
make certs
bash scripts/check_room_scripts.sh
```

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
