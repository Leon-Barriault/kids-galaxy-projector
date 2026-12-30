# Gate log

Intent: 261229-windows-room-review
Times are America/Toronto.

## Gate 1: Inception

- Not needed. The bugfix profile goes from the problem statement to Construction.
- Notes: On 2026-12-29 at 14:31 Léon asked for the review. He was told the first
  results the same afternoon, and that the repairs come as pull requests.

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | #125, `fix/setup-wizard-answers` | 2026-12-29 | Approved: "merge #125 and 126 and make sure to produce a .exe installer" | 2026-12-29 17:35 | Home Wi-Fi only says which Wi-Fi the tablets use. Both keep their cards |
| B2 | #126, `fix/windows-installer-gaps` | 2026-12-29 | Approved with B1 | 2026-12-29 17:35 | GitHub built and tested the installer from `main`, run 54. It is not signed. Not yet tried on the computer of a real room |
| B3, after his look at the README | #127, `fix/find-the-installer` | 2026-12-29 | Approved: "yes merge it" | 2026-12-29 18:22 | At 17:54: "it's hard in the read me to find the installer .exe files". The release page had none: the last version is older than the installer. The link was tried from outside at 18:32, without an account |

## Release

- Tag: `v1.4.0`
- Decision: see [the release in 261229-holidays](../261229-holidays/gates.md#release)
- Decided at: 2026-12-30 08:29
- Physical checklist: open
