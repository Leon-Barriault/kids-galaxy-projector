# Gate log

Intent: 261229-holidays
Times are America/Toronto.

## Gate 1: Inception

- Ready for Léon: 2026-12-29
- Decision: Approved: "yes", to "Shall I go ahead with the whole holiday plan, St. Patrick's
  Day included?"
- Decided at: 2026-12-29 18:53
- Notes: He saw the twelve scenes and the plan, and asked for two changes. At 17:34: "the
  little moon in the corner might be a bit too much", "maybe just during the first loading".
  At 17:38: "maybe popup also that moon when clicking on the text for the text of the
  holiday". At 18:22: "one for st-patrick's day would be great for the holiday. with the
  cloves, leprecaun instead of the astronaut, green hue". All three are in story 1.
- His ideas for the friends came after the gate, while B2 was built. At 19:48: "satelites
  could be cauldrons for st-patricks day, and easter eggs for easter". At 19:49: "st
  valentine astronaut could be a cupidon". At 19:53: "can you make the base astronaut
  better?". The first sketch looked like a toy. At 19:57: "naw, not good enough". The
  spacewalk suit came next. At 20:00: "better". They are story 6 and Bolt B4.

Artifacts:

- intent.md
- stories.md
- units.md
- bolt-plan.md

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | #128, `feat/holiday-moons` | 2026-12-29 | Approved: "you may", to "Once you have seen it on your laptop: shall I merge #128, the twelve holidays on the wall?" | 2026-12-29 19:46 | The wall was built as a trial before Gate 1, to have something to show. How smooth it is on a computer with Intel Iris Xe graphics has not been measured |
| B2 | #129, `feat/holiday-calendar` | 2026-12-30 | Approved: Léon merged it himself. The question was: "Shall I merge these three, in this order: #129 (the holiday calendar), #130 (the calendar on the manager tablet) and #131 (the holiday friends and the new astronauts)?" | 2026-12-30 08:27 | |
| B3 | #130, `feat/manager-tablet-holidays` | 2026-12-30 | Approved: Léon merged it himself, with B2 | 2026-12-30 08:28 | |
| B4 | #131, `feat/holiday-friends` | 2026-12-30 | Approved: Léon merged it himself, with B2 | 2026-12-30 08:28 | The friends and the astronauts have not been measured on a computer with Intel Iris Xe graphics |

## Release

- Tag: `v1.4.0`, with everything that was merged since 1.3.0
- Ready for Léon: 2026-12-30
- Decision: Approved: "let's create a release with all of these changes"
- Decided at: 2026-12-30 08:29
- Physical checklist: open. Léon was told on the same morning that nobody has tried this on a
  projector, on a Windows room PC, or on his laptop. No room is updated before the checklist in
  [release-readiness.md](../../../release-readiness.md) is walked.
- Notes: The long wall checks were green on `main` at 08:43. At 08:35 he added: "adjust the
  documentation as well". Pull request #132 has the number, the notes and the documentation.
  The update guide was tried in a pretend Ubuntu room with the real scripts of 1.3.0. After
  the update no tablet could connect, so the same pull request repairs that. It is merged on
  these two messages, once its checks are green. There was no separate question about it.
