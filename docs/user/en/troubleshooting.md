# When something goes wrong

Find the heading that matches what you see.
Do the steps in order.
Stop when the room works.
Open Ubuntu and go to the project folder before you paste a command.

```bash
cd /home/omega/kids-galaxy-projector
```

<!-- section: how -->

## How to use this page

<!-- step: how-match -->

1. Read the line that starts with You see.
   Pick the section that matches.
   Do not try every fix on the page.

   **What you should see.** One heading that matches the screen.

   **If not.** Ask a helper and show them the words on the screen.

<!-- fix: how -->

> **If this does not work**
>
> Do not erase a tablet until a step tells you to.

<!-- problem: emulator-online -->

## The emulator never comes online

**You see:** `Waiting for all target devices to come online`.
It stops after about 5 minutes.
The build already worked.
This is Windows with WSL2.

<!-- step: emulator-offline -->

1. Open PowerShell.
   Paste this line.

```powershell
adb devices
```

   If the emulator line says `offline`, open Device Manager.
   Open the menu for that device.
   Choose Cold Boot Now.
   Open Edit, then Advanced settings.
   Set Boot option to Cold boot.

   **What you should see.** The same line now ends with `device`.
   The emulator shows its home screen.

   **If not.** Do the next step.

<!-- step: emulator-hypervisor -->

2. Turn on Windows Hypervisor Platform.
   Open Start.
   Search for Windows features.
   Tick Windows Hypervisor Platform.
   Restart the PC.

   **What you should see.** The box stays ticked after the restart.

   **If not.** A helper must turn that Windows feature on.

<!-- step: emulator-cold-boot -->

3. In Android Studio, open Device Manager.
   Start your emulator from that list.

   **What you should see.** The emulator home screen.

   **If not.** Use an image for API 34 or API 35.
   This app does not need an API 37 image to run.

<!-- step: emulator-adb -->

4. Open PowerShell.
   Paste this line.
   If Ubuntu is open, paste the same line there first.
   Press Run in Android Studio again.

```powershell
adb kill-server
```

   **What you should see.** The app opens in the emulator.

   **If not.** Close Ubuntu.
   Paste the line again.
   Press Run once.

<!-- fix: emulator-online -->

> **If this does not work**
>
> Do not pick an emulator name that is not in Device Manager.
> The project does not choose an emulator for you.

<!-- problem: no-picture -->

## The wall has no picture

**You see:** a dark wall, the wrong input, or a no-signal message.

<!-- step: no-picture-power -->

1. Check the projector power light.
   Check the PC power light.
   Turn on anything that is off.

   **What you should see.** Both power lights are on.

   **If not.** Plug each one into wall power.

<!-- step: no-picture-hdmi -->

2. Push the HDMI plug in at both ends.
   Press the source button until it says HDMI.

   **What you should see.** The Windows desktop on the wall.

   **If not.** Try a second HDMI cable.

<!-- step: no-picture-page -->

3. On Windows, open Chrome.
   Go to `http://127.0.0.1:8000/`.

   **What you should see.** The dark sky and the waiting words.

   **If not.** Do the next step.

<!-- step: no-picture-setup -->

4. In Ubuntu, in the project folder, paste this line.

```bash
bash scripts/setup_room.sh
```

   Then paste this line.

```bash
bash scripts/open_projector.sh
```

   **What you should see.** Chrome opens the sky on Windows.

   **If not.** Read the last lines. They name the missing piece.

<!-- fix: no-picture -->

> **If this does not work.**
>
> Check the projector or the cable.
> The PC screen can still look fine.

<!-- problem: no-connect -->

## The tablet cannot connect

**You see:** a message that the galaxy cannot be reached, or the planet never appears.

<!-- step: no-connect-wifi -->

1. Look at the tablet Wi-Fi name.
   On a locked kid tablet, use the manager tablet for this check.
   Join `KidsGalaxy`.
   Do not join the daycare Wi-Fi.

   **What you should see.** The same Wi-Fi name as the PC.

   **If not.** Forget other networks on the tablet, then join `KidsGalaxy`.

<!-- step: no-connect-address -->

2. In the drawing app, press and hold the galaxy name.
   Answer the number question.
   The tablet address is `https://192.168.0.52:8443`.

   **What you should see.** A check mark, and no certificate warning.

   **If not.** Use that address. Do not type a daycare address.

<!-- step: no-connect-restart -->

3. In the project folder, paste this line.

```bash
bash scripts/setup_room.sh
```

   **What you should see.** `The galaxy computer is running.`

   **If not.** If the PC is not at `192.168.0.52`, setup stops and keeps that address.
   Join `KidsGalaxy` and run the line again.
   Do not add `CHANGE_ADDRESS=1` unless a helper means to move the room.

<!-- fix: no-connect -->

> **If this does not work**
>
> Use the travel router named `KidsGalaxy`.
> Do not use the daycare Wi-Fi.
> The Windows hotspot is only a spare, and its address is `192.168.137.1`.

<!-- problem: not-linked -->

## A tablet is no longer linked, or comes from another room

**You see:** `This tablet is no longer linked`, or `This tablet belongs to another room.`
The second one also comes when the room was erased and installed again.

<!-- step: not-linked-code -->

1. Make a code for the tablet.
   On a manager tablet, or on the manager page of the PC, choose Tablets.
   Choose Link again beside the name of the tablet.
   If there is no such button, choose Add a tablet and use only the third step.
   Do the same for a tablet from another room.

   **What you should see.** A QR code, and the time that is left.

   **If not.** If no manager tablet is linked, open `http://127.0.0.1:8000/setup` on the PC and choose Link the manager tablet.

<!-- step: not-linked-scan -->

2. On the tablet that is no longer linked, tap Link again (adult), then scan the code.
   On a manager tablet the button is Scan the QR code.

   **What you should see.** The words `Tablet linked!`

   **If not.** Each code works once, and only for a few minutes. Make a new one.

<!-- step: not-linked-other-room -->

3. If the tablet says that it belongs to another room, open Add a tablet on the manager page.
   Compare the number on both screens, then choose Allow.
   If the tablet still shows its tools, open the list of systems.
   In the drawing app, press and hold the galaxy name. Answer the number question, then tap Change the galaxy.
   In the manager app, tap the name of the system.
   Tap Scan the QR code of the room, scan the code, then tap Replace.

   **What you should see.** The words `Tablet linked!` The tablet now belongs to this room only.

   **If not.** If there is no such button, the tablet has an older app. Install the new one first.

<!-- fix: not-linked -->

> **If this does not work**
>
> Check the date and the time of the PC and of the tablet.
> Run `bash scripts/check_room.sh`. It says when the cancel list is too old.

<!-- problem: stuck-lock -->

## The kid tablet is stuck in lock mode

**You see:** only the drawing app, and you need Settings or another app.

<!-- step: stuck-home -->

1. Press Home.

   **What you should see.** The drawing app stays open.
   That means lock mode is doing its job.

   **If not.** Use the manager tablet for grown-up tasks.

<!-- step: stuck-usb -->

2. Plug the kid tablet into the PC.
   Share it with Ubuntu, as in the install guide.
   Tap Allow if you see it.
   Paste this line only when a helper is with you.

```bash
adb shell am task lock stop
```

   **What you should see.** The normal tablet screen for a moment.
   The drawing app may lock again when it opens.

   **If not.** `adb devices` must end with `device` before this line can work.

<!-- step: stuck-erase -->

3. The sure way out is to erase the tablet.
   Ask a helper before you do this.
   You will run the kid tablet setup again afterward.

   **What you should see.** A helper agrees before you erase it.

   **If not.** Unplug the tablet and use the manager tablet.

<!-- fix: stuck-lock -->

> **If this does not work**
>
> Do not keep guessing button presses in front of the children.
> Unplug the tablet and use the manager tablet until a helper can erase it.

<!-- problem: wrong-language -->

## The language is wrong

**You see:** French when you wanted English, or the other way around.

<!-- step: wrong-language-tablet -->

1. On the manager tablet, tap EN / FR.

   **What you should see.** The app reopens in the other language.
   Your choice stays on that tablet.
   On the kid tablet, hold EN / FR and answer the number question.

   **If not.** Tap EN / FR once more.

<!-- step: wrong-language-wall -->

2. If only the wall is wrong, open the Sky tab of the manager app.
   Find Projector language.
   Tap English or Français.

   **What you should see.** The new words on the wall.

   **If not.** Reload Chrome at `http://127.0.0.1:8000/`.

<!-- fix: wrong-language -->

> **If this does not work**
>
> A new tablet follows the tablet language the first time.
> Tap EN / FR once to set the choice you want.

<!-- problem: wrong-holiday -->

## The wall shows the wrong holiday

**You see:** a holiday that is over, no holiday at all, or somebody new beside a planet.

<!-- step: wrong-holiday-auto -->

1. On the manager tablet, open the Sky tab.
   Choose Automatic.

   **What you should see.** A line says which sky is on the wall now, and which one comes next.

   **If not.** Look for the word Off on a holiday. Tap that holiday to turn it on.

<!-- step: wrong-holiday-province -->

2. Find Province under the holidays, and choose yours.

   **What you should see.** The holidays of your province have dates.

   **If not.** Check the date and the clock of the PC.

<!-- step: wrong-holiday-friend -->

3. On some holidays a visitor takes the place of the astronaut or of the satellite.
   It is Cupid, a leprechaun, a rabbit, a little witch or Santa.

   **What you should see.** The friend that the child chose is back after the holiday.

   **If not.** A holiday begins days before. Tap it in the Sky tab to turn it off.

<!-- fix: wrong-holiday -->

> **If this does not work**
>
> Press F5 in Chrome to load the wall again.

<!-- problem: certificate -->

## A certificate error

**You see:** the app closes at once, or it says the connection is not trusted.

<!-- step: certificate-same-wifi -->

1. Put the tablet on `KidsGalaxy`.
   Try again.

   **What you should see.** The warning is gone.

   **If not.** A wrong network can look like a bad ID card. Do the next step.

<!-- step: certificate-rebuild -->

2. The tablets keep `192.168.0.52` unless you change it on purpose.
   Join `KidsGalaxy` so the PC is at that address.
   Then paste this line.

```bash
bash scripts/setup_room.sh
```

   Use the next line only when a helper means to move the room.
   Then build the tablet apps again.

```bash
CHANGE_ADDRESS=1 SERVER_IP=192.168.0.52 bash scripts/setup_room.sh
```

   Use this line when the address card is near its date and the address stays the same.

```bash
NEW_CERTIFICATES=1 bash scripts/setup_room.sh
```

   **What you should see.** `The galaxy computer is running.`
   The tablet address is still `https://192.168.0.52:8443`.

   **If not.** Do not build new apps until the helper confirms a real address change.

<!-- step: certificate-right-app -->

3. Use the drawing app on the kid tablet.
   Use Kids Galaxy Manager on the grown-up tablet.

   **What you should see.** Each tablet opens its own app.

   **If not.** The ID cards are not the same. Swapping them causes this error.

<!-- fix: certificate -->

> **If this does not work**
>
> Do not copy ID card files into email or a chat.
> Ask a helper to repeat the setup on the galaxy computer.

<!-- problem: print -->

## Print or STL failed

**You see:** a message that the export failed, or the wait message never ends.

<!-- step: print-wifi -->

1. Check that the manager tablet is on `KidsGalaxy`.
   Tap Print the card or Save for 3D printing again.
   Wait one minute for the 3D file.

   **What you should see.** The print box, or a file that ends in `.stl`.

   **If not.** Do the next step.

<!-- step: print-save -->

2. If there is no printer, save the PDF when the tablet offers it.
   Open that PDF in a PDF app and print from there.

   **What you should see.** A saved PDF.

   **If not.** Restart the manager app.

<!-- fix: print -->

> **If this does not work**
>
> Restart the manager app.
> If the wall page is also down, run `bash scripts/setup_room.sh` first.

<!-- problem: manager-page -->

## The manager page does not open

**You see:** a PIN you do not know, a warning about the wall, or no page at all.

<!-- step: page-forgot -->

1. If you forgot the PIN of a Windows room, open the Start menu.
   Choose Forget the manager PIN. Windows asks for permission: choose Yes.
   In a room with Ubuntu, paste this line in Ubuntu instead.

```bash
bash scripts/reset_manager_pin.sh
```

   Then open the page and choose a new one.

   **What you should see.** The page says Choose a PIN.

   **If not.** On Windows, an administrator of the computer must choose Yes.
   In Ubuntu, go to the project folder and paste the line again.

<!-- step: page-extend -->

2. If the page warns you about the wall, hold the Windows key and press P.
   Choose Extend.
   With no projector, click No projector is connected, or Skip.

   **What you should see.** The page asks for the PIN.

   **If not.** Check the HDMI plug. Windows must find two screens.

<!-- step: page-wrong-screen -->

3. If the page opens on the wall, drag its window to your own screen.

   **What you should see.** The sky on the wall again.

   **If not.** In the Windows display settings, make your own screen the main one.

<!-- step: page-missing -->

4. If there is no page, open the wall page `http://127.0.0.1:8000/` on the PC.

   **What you should see.** The sky. The manager page works on this PC too.

   **If not.** The galaxy is not running. Paste `bash scripts/setup_room.sh`.

<!-- fix: manager-page -->

> **If this does not work**
>
> Use the manager tablet meanwhile.
> It has the same tools.

<!-- problem: slow -->

## A planet is slow to appear

**You see:** the tablet says it sent the planet, but the wall waits.

<!-- step: slow-wait -->

1. Wait about 15 seconds.
   The first planet after a start can be slow.

   **What you should see.** The planet arrives without another tap.

   **If not.** Do the next step.

<!-- step: slow-reload -->

2. Reload the galaxy page on the PC.
   Press F5 in Chrome.

   **What you should see.** The planets that were already saved.
   After a stop and a start, the wall reconnects by itself in about 15 seconds.

   **If not.** Check `KidsGalaxy`, then try one more launch.

<!-- fix: slow -->

> **If this does not work**
>
> Do not tap Launch many times.
> The room asks the child to wait a moment between planets.

<!-- section: onsite -->

## At the daycare

Use this section when you are in the room with the children.
The travel router is the only network.

<!-- problem: onsite-router -->

## The travel router is not up

**You see:** no Wi-Fi light, or `KidsGalaxy` is missing from the list.

<!-- step: onsite-router-power -->

1. Plug the router into wall power or the power bank.

   **What you should see.** A steady Wi-Fi light.

   **If not.** Try the other power source.

<!-- step: onsite-router-wifi -->

2. On the PC, join `KidsGalaxy`.
   Do not join the daycare Wi-Fi.

   **What you should see.** The Wi-Fi name is `KidsGalaxy`.

   **If not.** Move the router closer and open the Wi-Fi list again.

<!-- fix: onsite-router -->

> **If this does not work**
>
> Do not spend the visit on the Windows hotspot.
> Its address is `192.168.137.1`, and it often will not start with no internet to share.

<!-- problem: onsite-docker -->

## Docker Desktop is running

**You see:** the whale icon, or the host setup line stops.

<!-- step: onsite-docker-quit -->

1. Right-click the whale icon.
   Choose Quit Docker Desktop.
   Turn off Start Docker Desktop when you sign in.

   **What you should see.** The whale icon is gone.

   **If not.** Open Startup apps and turn Docker Desktop off.

<!-- step: onsite-docker-again -->

2. In the project folder, paste the host line again.

```bash
bash scripts/setup_host.sh
```

   **What you should see.** `The galaxy computer programs are installed.`

   **If not.** The line stops while Docker Desktop is still running.
   You should see `Docker Desktop is running on Windows.`
   Quit it, then paste the line again.

<!-- fix: onsite-docker -->

> **If this does not work**
>
> Leave Docker Desktop closed for the whole visit.
> Ubuntu Docker is the one this room uses.

<!-- problem: onsite-address -->

## The PC address changed

**You see:** setup stops, and the address is not `192.168.0.52`.

<!-- step: onsite-address-join -->

1. Join `KidsGalaxy` on the PC.
   Forget the daycare Wi-Fi.

   **What you should see.** The Wi-Fi name is `KidsGalaxy`.

   **If not.** The travel router light must be on first.

<!-- step: onsite-address-check -->

2. In Ubuntu, paste `hostname -I`.

   **What you should see.** `192.168.0.52`

   **If not.** Run `wsl --shutdown` in PowerShell, open Ubuntu, and check again.

<!-- step: onsite-address-keep -->

3. Paste `bash scripts/install_room.sh`.
   If the PC is at `192.168.0.52`, setup keeps that address.
   If the router gave a new address, setup renews the address card.
   Tablets can find the room as `kids-galaxy.local`.
   The tablet apps do not need to be built again.

   **What you should see.** `The galaxy computer is running.`

   **If not.** Join `KidsGalaxy`, then run the same line again.
   If a tablet still cannot connect, type the address from the paper card.

<!-- fix: onsite-address -->

> **If this does not work**
>
> Do not join the daycare Wi-Fi to chase a new address.
> Stay on `KidsGalaxy` when that router is in the room.

<!-- problem: onsite-tablet -->

## The tablet cannot find the projector

**You see:** the drawing sends, but the wall never shows the planet.

<!-- step: onsite-tablet-same -->

1. Put the tablet and the PC on `KidsGalaxy`.

   **What you should see.** Both show that same name.

   **If not.** Leave the daycare Wi-Fi.

<!-- step: onsite-tablet-sky -->

2. On Windows, open `http://127.0.0.1:8000/`.

   **What you should see.** The dark sky.

   **If not.** In the project folder, run `bash scripts/setup_room.sh`, then open the wall again.

<!-- step: onsite-tablet-wait -->

3. Tap Launch once.
   Wait about 15 seconds.

   **What you should see.** The new planet on the wall.

   **If not.** Reload the wall page.
   The wall also reconnects by itself in about 15 seconds.

<!-- fix: onsite-tablet -->

> **If this does not work**
>
> Check the router light, then the address `192.168.0.52`, then Docker Desktop.

<!-- problem: onsite-usb -->

## Ubuntu cannot see the tablet

**You see:** `No tablet is ready` after you plug the cable into the PC.

<!-- step: onsite-usb-share -->

1. Follow the USB share steps in the install guide.
   Plug in one tablet, tap Allow, then attach it to Ubuntu.

   **What you should see.** `adb devices` ends with `device`.

   **If not.** Use the same USB port as the code on the paper card.

<!-- fix: onsite-usb -->

> **If this does not work**
>
> A charge-only cable will not show a tablet.
> Swap in a data cable and attach again.

<!-- problem: onsite-folder -->

## A command says it cannot find the script

**You see:** `No such file` after you paste a line.

<!-- step: onsite-folder-open -->

1. Open Ubuntu.
   Paste this line.

```bash
cd /home/omega/kids-galaxy-projector
```

   **What you should see.** `pwd` prints `/home/omega/kids-galaxy-projector`.

   **If not.** You pasted the command in PowerShell or in the wrong folder.
   Open Ubuntu first.

<!-- fix: onsite-folder -->

> **If this does not work**
>
> The name on the Ubuntu line must be `omega`.
> Close a window that says `root` and open Ubuntu again.

<!-- problem: native-houston -->

## Houston is stopped on a native Windows PC

**You see:** the wall does not open, and this PC has no Ubuntu app.

<!-- step: native-houston-start -->

1. Open the Start Menu.
   Choose Kids Galaxy.
   Choose Start Houston.

   **What you should see.** A message says that Houston is ready.

   **If not.** Choose Service status and logs.
   A box says what runs, and offers to open the logs.
   Ask a helper if Houston is not installed.

<!-- step: native-houston-wall -->

2. Choose Open the projector wall.

   **What you should see.** The dark sky.

   **If not.** Open `http://127.0.0.1:8000/` on this PC.

<!-- fix: native-houston -->

> **If this does not work**
>
> Restart the PC.
> Houston should start by itself.

<!-- problem: native-setup-failed -->

## Native Windows setup failed

**You see:** Setup stops, or the wizard never opens.
This PC has no Ubuntu app.

<!-- step: native-setup-log -->

1. Read the message of setup. It says what is in the way.
   The same sentence is in `%ProgramData%\KidsGalaxy\logs\setup-problem.txt`.

   **What you should see.** One sentence, and what to do.
   On French Windows, a current setup file does not stop at the secret-folder lock.
   If the certs folder says access denied, run the newer setup file as administrator.

   **If not.** Show a helper the last lines of `install.log` in the same folder.

<!-- step: native-setup-port -->

2. Does the sentence say that a port is already used?
   Another program has the door of the room. It is often an older galaxy in Ubuntu or Docker.
   Stop that room first. The page [A Windows room without Ubuntu](windows.md) tells how.

   **What you should see.** `http://127.0.0.1:8000/` no longer opens a sky.

   **If not.** Restart the PC and do not open Ubuntu or Docker.

<!-- step: native-setup-retry -->

3. Run `KidsGalaxyServer-Setup.exe` again as administrator.
   A leftover room key does not block this second run.
   A certs folder that nobody can open does not block this second run.

   **What you should see.** Setup finishes, and `http://127.0.0.1:8000/setup` opens.
   No empty PowerShell window stays open after setup.
   While Houston starts, `install.log` may say it is waiting. That line is normal.

   **If not.** Keep `install.log` and ask a helper.

<!-- fix: native-setup-failed -->

> **If this does not work**
>
> Do not install Git just to finish Houston.
> The setup file already carries OpenSSL.
> If a French message shows broken letters, run the newer setup file.

<!-- problem: native-link -->

## A tablet cannot be linked on native Windows

**You see:** the setup page asks for Ubuntu, or pairing never opens.

<!-- step: native-link-fresh -->

1. Open `http://127.0.0.1:8000/setup` on this PC.
   Go to the step Manager tablet.
   Choose Link the manager tablet and follow the three steps.

   **What you should see.** The square stays on this computer.
   The page never asks for Ubuntu or bash.

   **If not.** Stay on this PC. A tablet cannot open `/setup`.

<!-- step: native-link-later -->

2. After a manager tablet is linked, open the Start Menu.
   Choose Kids Galaxy.
   Choose Link a tablet.
   Windows asks for administrator approval.
   Type the setup code on the setup page.

   **What you should see.** Pairing stays open for 15 minutes.

   **If not.** Ask a helper who can approve the Windows prompt.

<!-- step: native-link-door -->

3. If a desktop browser opens `https://` and the room address, read the page.
   That door is only for linked tablets.
   Link a tablet from setup on this PC.

   **What you should see.** A short page, not a line of JSON.

   **If not.** Check that the tablet has its room card.

<!-- fix: native-link -->

> **If this does not work**
>
> Anyone at this PC can open `/setup`.
> After a manager exists, pairing needs administrator approval.
> The tablet door still needs a room card.
