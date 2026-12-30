# Bolt plan

Intent: 261229-holidays
Profile: feature

| Bolt | Units | Size (hours) | Branch | Verification |
|---|---|---|---|---|
| B1 | U1 | 2 | `feat/holiday-moons` | Measured scenes, season check in a real browser, memory of the wall, Léon's laptop |
| B2 | U2, U3, U4, U5 | 2 | `feat/holiday-calendar` | Every day of thirty years, page and wizard in a real browser, settings of an older room |
| B3 | U6 | 1 | `feat/manager-tablet-holidays` | Unit tests, lint, pictures of four devices |
| B4 | U8 | 2 | `feat/holiday-friends` | Measured friends, astronauts and seasons in a real browser, memory of the wall, Léon's laptop |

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

## Bolt B2

### Goal

The room knows its holidays, says what comes next, and gives one child the sky for a day.

### Acceptance criteria covered

1. Story 2 and story 5, all criteria
2. Story 3 and story 4, on the manager page. The tablet follows in B3.

### Verification commands

```bash
make test
bash scripts/js/run-checks.sh
python scripts/check_seasonal_themes.py
python scripts/check_manager_page.py
python scripts/check_setup_page.py
```

### Demo for Léon

On the manager page open Sky, press "Today only", type a few words, press Birthday.

## Bolt B3

### Goal

The manager tablet shows the same calendar as the page, and gives the same sky for one day.

### Acceptance criteria covered

1. Story 3 and story 4, on the manager tablet

### Verification commands

```bash
cd android && ./gradlew :manager:testDebugUnitTest :manager:lintDebug
```

### Demo for Léon

Open the Sky tab of the tablet, press "Today only", type a few words, press Birthday.

## Bolt B4

### Goal

The friends of every planet dress up on five holidays, and the astronaut looks real.

### Acceptance criteria covered

1. Story 6, all criteria

### Verification commands

```bash
bash scripts/js/run-checks.sh
python scripts/check_astronauts.py
python scripts/check_seasonal_themes.py
python scripts/check_wall_memory.py
python scripts/check_planet_visits.py
```

### Demo for Léon

Open the wall in a theme with a planet that has an astronaut and a satellite. Wait for a
visit. Then print its card.

## Mapping check

- Every unit is assigned to a Bolt.
- Each Bolt names its verification before coding starts.
