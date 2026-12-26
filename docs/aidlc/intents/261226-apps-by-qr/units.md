# Units of work

Intent: 261226-apps-by-qr

| Unit | Stories | Depends on | Notes |
|---|---|---|---|
| U1 Try both ways on a real tablet | 1, 3 | none | Hand-made codes and files. Decides whether U4 is built. |
| U2 Temporary links in the server and the gateway | 1, 2 | U1 | ADR for the plain link. |
| U3 Screens | 1, 2 | U2 | Setup page, manager app, phone page. Manager page if it exists by then. |
| U4 Welcome-screen code | 3 | U1, U2 | The kid app answers Android's two setup questions. |

## Mapping check

- Every story is listed in at least one unit.
- Every unit names the stories it delivers.
