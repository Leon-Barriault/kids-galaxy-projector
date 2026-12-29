# Intent: the Windows room is complete

- Date: 2026-12-29
- Profile: bugfix
- Author: Léon asked: "can you review the installer and configuration wizard that was
  made just to confirm everything is complete there"
- Reviewed against: [stories 2 to 4](../261228-windows-server-installer/stories.md) of
  the Windows installer and [ADR 0008](../../../decisions/0008-windows-native-server.md)

## Verdict

Setup installs, upgrades, recovers after a failure and uninstalls. GitHub proves it on
a real Windows for every change. The five steps of the page exist in English and in
French. The review below is what was missing for a room to use both without help.

## Problem

### The setup page

1. Three answers were saved and used nowhere. The name of the room did not reach the
   tablets, the time zone did not reach the holidays, and Home Wi-Fi changed nothing.
2. The page was built again every two seconds. An open list closed, and the keyboard
   lost its place. A save that failed forgot what was typed.
3. Opening the page months later put Calm sky and the language of the wall back to what
   they were on the first day.
4. While the page was open, Windows started two PowerShell programs every two seconds
   to look at the firewall, on the computer that also draws the wall.
5. The page said that tablets find the room as `galaxy.local`. No computer answers to
   that name. It also said that the room could be found when its announcement had failed.
6. A room with the name of another one on the same network was not announced at all. A
   long name with accents was not either.
7. On Windows some sentences still spoke about the "setup line" of Ubuntu and about a
   "firewall script". After the page was loaded again it asked for a code that nobody
   had seen. The last step had no place for the code of the Start menu.
8. In the window that Windows opens for this page, every step began half way down.

### The installer

9. The setup window could never open for a normal user: it keeps its files beside its
   program, and nobody may write in Program Files. The browser opened instead.
10. In that window, the link to the network settings did nothing, and the wall opened
    inside the small window instead of on the projector.
11. "Service status and logs" closed before anybody could read it. Start and Stop said
    nothing. The guide promised a word from the tray that did not exist.
12. A room that still runs in Ubuntu or Docker on the same computer answered the health
    check of setup, so setup could look successful for the wrong server.
13. The box with the setup code closed before the page opened that asks for it.
14. An upgrade left the files of the old version, and an uninstall left files behind.
    After an upgrade the tray showed two icons.
15. No guide told how to install a Windows room. Only the README did.
16. The language of the room is in a folder that only the person who installed it may
    open. Under the everyday account of a daycare, the tray and the shortcuts could stop
    with an error.
17. While Houston was stopped, the shortcuts said to run setup again.
18. Nobody could find the installer. The README names it deep in the text, and the release
    page had no setup file: the last version is older than the installer.

## Users

The adult who prepares a room on a Windows computer without Ubuntu.

## Outcome

- Every answer on the setup page changes the room, and every problem on it comes with
  its repair.
- The Start menu, the tray and the setup window do what the guides say.

## In scope

- Bolt 1: the setup page and what its answers change (1 to 8)
- Bolt 2: the installer, its window, its tray and the guide (9 to 17)
- Bolt 3: a download link at the top of the README, and an installer behind it (18)

## Out of scope, and worth a decision later

- The two tablet apps are not published anywhere, so a room without Ubuntu needs a
  helper who builds them once.
- A button for the safety copy of a Windows room. The new guide tells how to copy the
  folder by hand, and GitHub tests that setup accepts such a copy.
- Opening the wall by itself when Windows starts.
- Moving a room from Ubuntu to the Windows installer without linking its tablets again.
- Running the two services as a smaller account than SYSTEM.

## Constraints

- No check of the tablet cards gets weaker.
- `/setup` keeps answering only on the computer itself.
- English and French together.

## Open questions

- None for these Bolts. Home Wi-Fi changes its meaning, see point 8 of ADR 0008: Léon
  decides with the merge.

## Specialist notes

### Product and UX

The five steps stand beside the card, with a tick only for what is really done. The
way on stays in sight in a low window. Problems are said once, where they are repaired.

### Security

Home Wi-Fi was described as a room without tablet cards. That was never built, and it
is not needed any more: since the cards come by QR code, a home gets the same
protection without any work. The two choices now only say which Wi-Fi the tablets use.

The setup window opens four things and refuses the rest: the page itself, the wall, the
manager page, and the network settings of Windows. Setup stops when another program holds
the port of the room, and checks that the server that answers is its own.

### Architecture and code quality

`RoomIdentity` is the one place that knows the name and the time zone of the room. The
announcement, `/api/galaxy` and the calendar ask it each time, so nothing has to be
restarted. Slow questions to Windows are remembered, and asked again sooner while
something is wrong.

`Get-KidsGalaxyRoomState` is the one place that knows whether the room runs. The tray,
the status box and the start and stop entries ask it. `RoomLinks` is the one list of what
the setup window may open, and GitHub runs it as it is.
