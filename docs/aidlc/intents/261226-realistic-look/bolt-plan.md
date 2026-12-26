# Bolt plan

Intent: 261226-realistic-look
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1, U2 | 1 | `feat/wall-orbits-and-strokes` | Lane check rewritten first; wall checks; picture rate on the room computer |
| B2 | U3, U4 | 1 | `feat/wall-sky-and-words` | Wall checks for each theme; 8-hour memory run; picture rate again |
| B3 | U5 | 1 | `feat/wall-visits` | New check for arrival, queue, reduced motion and clean wall |
| B4 | U6 | 1 | `feat/kid-tablet-look` | Android build and tests; one real tablet |
| B5 | U7 | 1 | `feat/manager-and-setup-look` | Android build and tests; setup page check |

Sizes are building time. They do not include CI, or Léon's checks in the room.

## Bolt B1

### Goal

Every planet large and on the wall, with clean brush lines.

### Acceptance criteria covered

1. Story 1, all criteria
2. Story 2, all criteria

### Verification commands

```bash
make verify
make check-projector
make check-render-math
```

### Demo for Léon

The wall with 12 planets, before and after, and the picture rate measured on
the room computer. **If the rate is not held, B2 does not start.**

## Bolts B2 to B5

Each one ends with the wall or a tablet in Léon's hands and a before and after
picture. The checks named in the table are written before the code.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
