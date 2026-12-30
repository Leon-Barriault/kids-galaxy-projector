# Gate log

Intent: 261226-field-room-reliability
Times are America/Toronto.

## Gate 1: Inception

- Not needed. The bugfix profile goes from the problem statement to
  Construction.
- Notes: On 2026-12-25 Léon asked for the review and the improvements, and asked
  to wait for the four open pull requests. He gave the go-ahead after merging
  them.

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | None: merged with git at Léon's request | 2026-12-26 | Approved: "push these to main" | 2026-12-26 08:35 | Every check that can run outside GitHub passed on the merged result. On `main`, GitHub's first run found a path in one new test that was too long for its folder. Corrected in `d8d6b65` |
| After B1 | #122, `fix/day-card-and-guides` | 2026-12-29 13:06 | Approved: "please do the merges please" | 2026-12-29 13:59 | Smaller findings of the same review: the printed day card, the guides, and the Python of the integration tests |

## Release

- Tag: `v1.4.0`
- Decision: see [the release in 261229-holidays](../261229-holidays/gates.md#release)
- Decided at: 2026-12-30 08:29
- Physical checklist: open
