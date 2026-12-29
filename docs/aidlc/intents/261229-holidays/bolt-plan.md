# Bolt plan

Intent: 261229-holidays
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 2 | `feat/holiday-moons` | Measured scenes, season check in a real browser, memory of the wall, Léon's laptop |
| B2 | U2, U3, U4, U5 | 2 | `feat/holiday-calendar` | Every day of thirty years, page and wizard in a real browser, settings of an older room |
| B3 | U6 | 1 | `feat/manager-tablet-holidays` | Unit tests, lint, pictures of four devices |

Sizes are building time. They do not include CI, or Léon's checks in the room.

## Bolt B1

### Goal

Twelve holidays on the wall, calm, with the planets in front.

### Acceptance criteria covered

1. Story 1, all criteria

### Verification commands

```bash
bash scripts/js/run-checks.sh
bash scripts/js/check_projector_static.sh
python scripts/check_seasonal_themes.py
python scripts/check_wall_memory.py
python scripts/check_planet_visits.py
```

### Demo for Léon

Open the wall in a theme, wait for half a minute, click on the name of the holiday.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
