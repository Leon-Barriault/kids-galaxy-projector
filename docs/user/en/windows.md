# A Windows room without Ubuntu

This page is for the grown-up who prepares a room on one Windows PC.
The setup file brings everything that the room needs.
This PC needs no Ubuntu, no Docker and no command lines each day.
A room that runs in Ubuntu keeps its own [set-up guide](production-setup.md).

<!-- section: who -->

## Who this page is for

You can do this if you can install a program on Windows.
You must be an administrator of this PC.
The PC runs Windows 10 or Windows 11.
The router, the projector and the tablets are the same as in the [set-up guide](production-setup.md).
Children should not do this setup.

<!-- section: words -->

## Words we use

**Houston.** The program that runs the room. It starts with Windows.

**The tray.** The small icons beside the clock. The Kids Galaxy planet lives there.
Windows may hide it behind the small arrow. Drag it out once, and it stays.

**The setup page.** Five steps on this PC. A tablet can never open it.

<!-- section: setup -->

## Install the room

About 20 minutes.

<!-- step: win-old-room -->

1. Does this PC already run a galaxy in Ubuntu? If not, go to the next step.
   Two rooms cannot run on one PC.
   In Ubuntu, go to the project folder and paste this line.

```bash
bash scripts/stop_room.sh
```

   Then open PowerShell as administrator in the project folder and paste these two lines.

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\kids-galaxy-autostart.ps1 -Remove
powershell -ExecutionPolicy Bypass -File scripts\windows\kids-galaxy-portproxy.ps1 -Remove
```

   **What you should see.** `http://127.0.0.1:8000/` no longer opens a sky.

   **If not.** Restart the PC and do not open Ubuntu.
   The tablets of the old room must be linked again.

<!-- step: win-file -->

2. Download [`KidsGalaxyServer-Setup.exe`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe), or get it from a helper.
   Get the file [`KidsGalaxyServer-Setup.exe.sha256`](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest/download/KidsGalaxyServer-Setup.exe.sha256) too.
   Open PowerShell in that folder and paste this line.

```powershell
Get-FileHash .\KidsGalaxyServer-Setup.exe
```

   **What you should see.** The same long number as in the second file.

   **If not.** Do not run the file. Get it again.

<!-- step: win-run -->

3. Open `KidsGalaxyServer-Setup.exe` and choose your language.
   Windows may say that it does not know this program.
   Choose More info, then Run anyway, only if the two numbers were the same.

   **What you should see.** The words `Kids Galaxy Houston is installed.`
   A small planet appears beside the clock.

   **If not.** Setup says what is in the way.
   If a port is already used, do the first step on this page.

<!-- step: win-page -->

4. The setup page opens. Choose the language, a name for the room, and the time zone.
   Choose the province too. The wall shows its holidays.
   Choose Continue.

   **What you should see.** The step Network and safety.

   **If not.** Click the planet beside the clock with the right button.
   Choose Open the setup wizard.

<!-- step: win-network -->

5. Read the four lines about the network.
   If a line has a yellow sign, do what it says. The page looks again by itself.

   **What you should see.** Four green signs.

   **If not.** Connect the PC to the travel router first.
   A daycare Wi-Fi often keeps the tablets away from the PC.

<!-- step: win-apps -->

6. Setup already put both tablet apps on this PC. You build nothing and copy nothing.
   The next step gives them to a tablet by QR code.

   **What you should see.** The button Share the app, under Get the app, in the next step.

   **If not.** Run the newest `KidsGalaxyServer-Setup.exe` again.

<!-- step: win-tablets -->

7. On the setup page, choose Link the manager tablet and follow its three steps.
   Then choose Continue. The page tells how to link each kid tablet.

   **What you should see.** The page says that the tablet is linked.

   **If not.** Read [Add a tablet with QR codes](production-setup.md).

<!-- step: win-wall -->

8. Connect the projector. Hold the Windows key, press P, and choose Extend.
   On the setup page, choose Open the projector wall.

   **What you should see.** The sky fills the projector. The setup page stays on the PC.

   **If not.** Click the sky. Hold the Windows key and Shift, then press the Right arrow.
   Press F11 for the full screen.

<!-- fix: setup -->

> **If this does not work**
>
> Run `KidsGalaxyServer-Setup.exe` again. It repairs the room and keeps the planets.
> Then read the page [When something goes wrong](troubleshooting.md).

<!-- section: day -->

## Each day

<!-- step: win-day-on -->

1. Turn on the router, the projector and the PC. Sign in to Windows.

   **What you should see.** The planet beside the clock says that Houston is ready.

   **If not.** Click the planet with the right button and choose Start Houston.

<!-- step: win-day-wall -->

2. Click the planet with the right button and choose Open the projector wall.
   Wake the tablets.

   **What you should see.** The sky, and the drawing app on the kid tablets.

   **If not.** Choose Service status and logs in the same menu.

<!-- step: win-day-off -->

3. At the end, use Before you leave on the manager tablet. Then shut down Windows.

   **What you should see.** The next morning the planets are still there, without names.

   **If not.** The manager page has the same button. Open it from the planet beside the clock.

If you forget the PIN of the manager page, open the Start menu.
Choose Forget the manager PIN, then choose a new one on the page. The planets stay.

<!-- section: update -->

## Update the room

<!-- step: win-update -->

1. Look at the page of the [newest version](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest). It says what is new.
   Download `KidsGalaxyServer-Setup.exe` there and run it on this PC.
   Do this before the children come. No planet can arrive for a few minutes.

   **What you should see.** The planets, the settings and the tablets are the same as before.

   **If not.** Setup says what is in the way. Run it again after that.

<!-- section: copy -->

## Make a safety copy

The copy holds the keys of the room. Lock the USB stick away like a key.

<!-- step: win-copy -->

1. Click the planet beside the clock with the right button and choose Stop Houston.
   Type `C:\ProgramData` in the address bar of a folder window. Windows hides this folder.
   Copy the folder `KidsGalaxy` to a USB stick.
   Then choose Start Houston.

   **What you should see.** The folder `KidsGalaxy` on the stick, with `certs`, `state` and `uploads`.

   **If not.** Only the person who installed the room can copy that folder.

<!-- step: win-copy-back -->

2. On a new PC, put the folder back in `C:\ProgramData` first.
   Then run `KidsGalaxyServer-Setup.exe`.

   **What you should see.** The planets are back, and the tablets need no new link.

   **If not.** The new PC must use the same router. Link the tablets again if they do not find it.

<!-- section: remove -->

## Remove the room

<!-- step: win-remove -->

1. Open Windows Settings, then Apps. Choose Kids Galaxy Houston, then Uninstall.
   Windows asks whether to erase the room too. Choose No to keep the planets, the settings and the tablets.
   Choose Yes to start clean. That cannot be undone, and each tablet has to be linked again.

   **What you should see.** The planet beside the clock is gone.
   A room that you kept stays in `C:\ProgramData\KidsGalaxy`. The next installation asks whether to use it.

   **If not.** Restart the PC and try again.
   Delete that folder by hand only if you never need it again.
