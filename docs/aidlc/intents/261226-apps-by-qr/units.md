# Units of work

Intent: 261226-apps-by-qr

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Try the welcome-screen code on a real tablet | 3 | none | Hand-made code and file. Decides whether U4 is built. |
| U2 Temporary links in the server and the gateway | 1, 2 | none | ADR for the plain link. It waited for U1 until 2026-12-29, see bolt-plan.md. |
| U3 Screens | 1, 2 | U2 | Setup page, manager app, phone page. Manager page if it exists by then. |
| U4 Welcome-screen code | 3 | U1, U2 | The kid app answers Android's two setup questions. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
