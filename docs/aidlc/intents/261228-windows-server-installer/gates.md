# Gate log

Intent: 261228-windows-server-installer
Times are America/Toronto.

## Gate 1: Inception

- Ready for Léon: 2026-12-28
- Decision: Approved. Phase 1 of the Windows Server Installer + Configuration
  Wizard, including documentation along the way.
- Decided at: 2026-12-28
- Notes: Architecture recorded in ADR 0008. The server is being renamed from
  `pi-server` to `houston` in pull request #111. Phase 1 code lives in
  `houston/`. Windows product paths use Houston.

Approved artifacts:

- intent.md
- stories.md
- units.md
- bolt-plan.md
- docs/decisions/0008-windows-native-server.md

## Gate 2: merge

| Bolt | Pull request | Ready for Léon | Decision | Decided at | Notes |
|---|---|---|---|---|---|
| B1 | #112, `cursor/windows-server-compat-dc19` | 2026-12-28 | Approved and merged | 2026-12-28 | Phase 1 runtime and docs. | |
| B2 | #116, `cursor/windows-native-installer-4702` | 2026-12-28 | Approved and merged | 2026-12-28 | Native installer, WinSW, Private firewall. | |
| B3 | #115, `cursor/setup-wizard-phase2-c78e` | 2026-12-28 | Approved and merged | 2026-12-28 | Bilingual `/setup` wizard. | |
| B4 | #117, `cursor/windows-phase4-controls-1e0c` | 2026-12-28 | Merged | 2026-12-28 14:44 | Tray, shortcuts, upgrade, field checklist. This row was completed on 2026-12-29 from the history of `main`. | |
| B4, repairs | #119, `cursor/windows-openssl-cnf-202b` | 2026-12-29 | Approved. "and do #119 once it is green" | 2026-12-29 12:19 | Houston 0.3.4: OpenSSL, locked folders, French Windows, tray. | |
