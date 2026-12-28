# Units of work

Intent: 261228-windows-server-installer

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Windows-safe Houston runtime | 1 | none | Phase 1. Code lives in `houston/`. ADR 0008. |
| U2 Native installer and service | 2 | U1 | Phase 2. Inno Setup, WinSW, Private firewall, ProgramData. Merged in pull request 116. |
| U3 Loopback setup wizard | 3 | U2 | Phase 3. Five bilingual steps on `/setup`. Merged in pull request 115. |
| U4 Tray, shortcuts, field checklist | 4 | U3 | Phase 4. Optional WebView2. Upgrade keeps ProgramData. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
- Units run in order. Phase 1 does not start the installer.
