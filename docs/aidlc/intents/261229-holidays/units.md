# Units of work

Intent: 261229-holidays

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 The scenes of the wall | 1 | none | Replaces the bot's decorations. New pictures for the theme cards. |
| U2 The calendar | 2, 3 | none | Pure rules, tested for every year until 2056. The room answers with the dates. |
| U3 One day and a few words | 4 | U1, U2 | Domain, settings file, route, wall. |
| U4 The manager page | 3, 4 | U2, U3 | |
| U5 The province in the setup wizard | 5 | none | |
| U6 The manager tablet | 3, 4 | U2, U3 | |
| U7 Guides | all | U4, U5, U6 | English and French, with the unit they describe. |
| U8 The friends of the planets | 6 | U1 | Added on 2026-12-29 after Léon's ideas for the friends. Replaces the bot's witch, rabbit, Santa and gift, and the old astronauts. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
