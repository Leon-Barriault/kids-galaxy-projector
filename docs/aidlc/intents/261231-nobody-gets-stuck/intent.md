# Intent: nobody gets stuck

- Date: 2026-12-31
- Profile: bugfix, with one small feature
- Author: Léon asked: "review code and come with a plan"
- Reviewed: version 1.6.0 (`c90de78`), read by hand and played

## Verdict

The code is in good order. The 1175 server tests pass and cover 91 percent. Roles, cards, the
PIN and the uploads are checked in the right places. Nothing found lets a stranger in.

What is weak is what happens after something goes wrong. A person then has no way on, or the
wall shows something wrong until somebody reloads it.

## Problems

| # | Problem | Seen how |
|---|---|---|
| 1 | A Windows room has no way out of a forgotten manager PIN. The page and the guide give a line for Ubuntu | Read: no Windows script exists |
| 2 | When the picture of a planet fails to load once, that planet stays invisible until the page is loaded again | Played in a browser: one failed request, and no second one after the five-minute look |
| 3 | A launch whose answer is lost says "Could not reach the galaxy". The child presses Launch again, and the planet is there twice | Played: the same upload twice gives two planets |
| 4 | A power cut during a launch can leave an empty picture. The wall keeps a place for it and never shows it | Played with an empty file: it is still listed. The write does not wait for the disk |
| 5 | After "erase the room", new in 1.5.0, a linked tablet says that the room does not answer. Nothing says to link it again | Read, not played: no code tells another room from no room |
| 6 | Two adults who add different kinds of tablet at the same time close the door for each other. The tablet that waits is forgotten | Played: one waits, the other page opens, none waits |
| 7 | The manager tablet still shows the third QR code instead of the number | Known since 1.5.0 |
| 8 | The check for known weaknesses in libraries can never turn red, so nobody hears of one | Read: every line ends in `\|\| true` |
| 9 | Pillow 13.0.0 has CVE-2026-137940. The room does not use the function (ImageMath), and no repaired version exists | `pip-audit`, and a search in the code |
| 10 | `AGENTS.md` still says that the wall shows 12 planets | Read. Léon decided 20 on 2026-12-30 |
| 11 | The Windows gateway writes a line for each request into a file that nothing limits | Read: nginx does this unless it is told not to |

## Out of scope

- Room cards renew by themselves. Windows cards end after 825 days and the cancel list after 800.
  This needs its own intent in 2027.
- One button for a safety copy on Windows.
- Protection of `main`, a setting that only Léon can change on GitHub.
- A tablet that is ready with one code (bolt B3 of `261226-apps-by-qr`).

## Approaches for problem 3

- **The room recognises the same drawing (chosen).** Nothing changes in the apps, so tablets
  that are not updated get it too.
- The app sends a number with each launch. This is exact, but needs a new app and a new field.
- The app asks after a failure whether the planet arrived. It costs a round trip at the
  moment when the Wi-Fi is bad.
