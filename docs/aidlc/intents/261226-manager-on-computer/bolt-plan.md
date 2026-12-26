# Bolt plan

Intent: 261226-manager-on-computer
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1, U2 | 1 | `feat/manager-page` | Role and session tests; gateway test; browser check with keyboard and 200 % zoom |
| B2 | U3, U4 | 1 | `feat/manager-page-sky-and-tablets` | Same, plus room script checks |

Sizes are building time. They do not include CI, or Léon's checks in the room.

## Bolt B1

### Goal

Unlock the page and look after the planets.

### Acceptance criteria covered

1. Story 1, all criteria
2. Story 2, criteria 1 to 4, for planets

### Verification commands

```bash
make verify
make certs
make check-projector
```

### Demo for Léon

On the room computer: choose a PIN, remove a planet, print a card, walk away and
find the page locked.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
