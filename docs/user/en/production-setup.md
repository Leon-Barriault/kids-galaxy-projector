# Set up the room so it keeps working

This page is for the grown-up who prepares the room.
It is not the programmer guide.
Programmer notes stay in `DEVELOPMENT.md`.
The install guide has the photos for cables and the first planet.
Do one step at a time.

<!-- section: who -->

## Who this page is for

You can do this if you can paste one line into Ubuntu.
A helper is useful for the router and the tablets.
Children should not do this setup.

<!-- section: words -->

## Words we use

**Galaxy computer.** The computer that makes the wall picture.

**Tablet door.** The address the tablets use.
It uses port `8443`.

**ID card.** A small file that proves which tablet is talking.
A child never types it.

**Cancel list.** The list of lost tablets the room no longer trusts.

**App key.** The stamp on the tablet apps from this room.

**Safety copy.** A private file with the planets and the ID cards.

**Lock mode.** The kid tablet stays in the drawing app.

**Paper card.** A sheet you fill in and keep in the room.

<!-- section: hardware -->

## What to have ready

Buy these before setup day.
The install guide lists the projector and the cables.

<!-- step: hardware-computer -->

1. The Windows 11 PC for this room.
   Ubuntu 22.04 runs inside it, as the user `omega`.
   It needs HDMI, or USB-C plus an HDMI adapter.
   It must open Chrome.

   **What you should see.** Windows shows a desktop on the projector.

   **If not.** Use the install guide section on placing the computer.

<!-- step: hardware-tablets -->

2. Two Android tablets.
   One is for children. One is for a grown-up.
   Read the specs section before you buy.

   **What you should see.** Both tablets turn on and charge.

   **If not.** Try the other charger and a data cable.

<!-- step: hardware-case -->

3. A thick rubber case and a screen protector for the kid tablet.
   The case lip must stand above the glass.
   The power button and the charge hole must still work.

   **What you should see.** The lip is higher than the screen.

   **If not.** Return the case. Buy one with a raised lip.

<!-- step: hardware-usb -->

4. One USB stick, and a drawer you can lock.
   The stick holds the safety copy and the app key.
   A data USB cable is also required for each tablet setup.

   **What you should see.** The stick shows up when you plug it into the computer.

   **If not.** Try another USB port.

<!-- step: hardware-power -->

5. A charger that came with each tablet.
   Do not share a tiny phone charger with the kid tablet.

   **What you should see.** A battery picture on each tablet.

   **If not.** Seat the cable until it stays in.

<!-- section: network -->

## The travel router is the only network

About 20 minutes.
Take that router to every daycare.
Its Wi-Fi name is `KidsGalaxy`.
The PC address on it is `192.168.0.52`.
Do not use the daycare Wi-Fi.
The Windows hotspot is only a spare.
Its limits are in the travel section.

<!-- step: network-paper -->

1. Get the paper card.
   Write the Wi-Fi name `KidsGalaxy`.
   Write the travel router password on the same card.
   Keep the card with the grown-up, not with the children.

   **What you should see.** `KidsGalaxy` and the password are on paper.

   **If not.** Open the router admin page and read the wireless name.

<!-- step: network-address -->

2. The galaxy computer address is `192.168.0.52`.
   The travel router reserves that address for this PC.
   Write it on the paper card.
   The computer name to write is `kids-galaxy`.

   **What you should see.** After a reboot, Ubuntu shows `192.168.0.52`.

   **If not.** Repeat the reserve step in the travel section.
   Do not continue with another address.

<!-- step: network-ports -->

3. Write these ports on the paper card.
   Tablets use `8443`.
   The wall page uses `8000` on the galaxy computer only.
   Finding the room uses `5353`.
   The tablet address is `https://192.168.0.52:8443`.

   **What you should see.** The paper card has `192.168.0.52` and the three port numbers.

   **If not.** Copy the numbers from this step before you go on.

<!-- step: network-isolation -->

4. Turn off guest isolation on the travel router.
   The tablets must be able to see the PC.
   Do not put the PC or the tablets on the daycare Wi-Fi.

   **What you should see.** A tablet on `KidsGalaxy` can open the computer address later.

   **If not.** Keep the computer and the tablets on `KidsGalaxy`.

<!-- fix: network -->

> **If this does not work**
>
> 1. The Wi-Fi icon should say `KidsGalaxy`.
> 2. In Ubuntu, paste `hostname -I` and look for `192.168.0.52`.
> 3. Do not use the daycare Wi-Fi. Do not use a cafe Wi-Fi.

<!-- section: wsl -->

## Windows with Ubuntu

This room uses the Windows PC named `DESKTOP-VJV7DLM`.
Ubuntu 22.04 runs inside it, as the user `omega`.
Docker already starts with Ubuntu.
Do this section before you prepare the galaxy computer.
The only Wi-Fi is the travel router named `KidsGalaxy`.
Do not join the daycare Wi-Fi.

<!-- step: wsl-version -->

1. Open PowerShell on Windows.
   Paste this line.

```powershell
systeminfo | findstr /B /C:"OS Name" /C:"OS Version"
```

   Then paste this line.

```powershell
wsl -l -v
```

   **What you should see.** The PC name and a distro name.
   On this PC the distro name is `Ubuntu`.
   Windows 11, including version 26H2, can use mirrored mode.
   Windows 10 uses NAT mode.
   Open Ubuntu in this project folder and paste the helper line.
   It prints the Windows commands with the real paths filled in.

```bash
bash scripts/print_windows_commands.sh
```

   The helper prints a folder that starts with `\\wsl$\` plus the distro name.
   On this PC that folder contains `Ubuntu` and `omega`.

   **If not.** Ask a helper before you go on. The PC name should be `DESKTOP-VJV7DLM`.
   In PowerShell, `wsl -l -q` shows the distro name.

<!-- step: wsl-mirrored -->

2. On Windows 11, open Notepad.
   Save this file as `C:\Users\your-name\.wslconfig`.
   The dot in front of the name is required.

```ini
[wsl2]
networkingMode=mirrored
```

   In PowerShell, paste `wsl --shutdown`.
   Open Ubuntu again.
   In Ubuntu, paste `hostname -I`.

   **What you should see.** An address that starts with `192.168`.
   On this PC, Ubuntu shows `192.168.0.52`.
   It should match the paper card.

   **If not.** The file is in the wrong folder, or `wsl --shutdown` was not run.
   Use the NAT step instead.

<!-- step: wsl-nat -->

3. On Windows 10, or if mirrored mode does not stick, keep NAT mode.
   Open Ubuntu once so it has an address.
   Open PowerShell as administrator.
   Paste the port-forward line that the helper printed.
   That line includes your distro name and your Linux user.

   **What you should see.** A line that says port `8443` forwards to an address that starts with `172`.
   Tablets still use the Windows address on the paper card.

   **If not.** Open Ubuntu first. The forward needs Ubuntu to be awake.
   Run the same line again after every `wsl --shutdown`.
   The sign-in task does this refresh for you.

<!-- step: wsl-firewall -->

4. In the same admin PowerShell window, paste the firewall line the helper printed.

   **What you should see.** Rules for `8443` and `5353`.
   On Windows 11 mirrored mode, a line also mentions the Hyper-V firewall.
   A rule you already named KidsGalaxy is kept.
   The script does not add a second copy for the same port.
   The rules apply to a private network only.
   A line also says whether any connected adapter is Public.

   **If not.** The window is not an admin window.
   Close it and open PowerShell with Run as administrator.
   If the script says the network is Public, it prints one line to set Private.
   Run that line only for the `KidsGalaxy` travel router.
   Leave a cafe network as Public.
   To take the script rules away later, add `-Remove` at the end of the line.
   Rules you made by hand stay in place.

<!-- step: wsl-mdns -->

5. The name `kids-galaxy.local` is a convenience.
   In mirrored mode it can work when the firewall allows port `5353`.
   The travel router can still hide that name.
   In NAT mode the name does not reach the tablets.
   Ubuntu would announce a `172` address that tablets cannot use.
   The forward script carries port `8443` only.
   It cannot carry the name.
   In both modes, write the Windows address on the paper card.
   The tablets must use that address.

   **What you should see.** The paper card shows a `192.168` address, not a `172` address.

   **If not.** Repeat the mirrored step or the NAT step before you build the apps.

<!-- step: wsl-docker -->

6. Quit Docker Desktop before you install Docker inside Ubuntu.
   Turn off Start Docker Desktop when you sign in.
   In Ubuntu, go to the project folder.
   Paste the program line from the next section.
   If Docker Desktop is still running, that line stops.
   Quit it, then run the line again.
   The script starts Docker with Ubuntu.
   It does not create a Wi-Fi hotspot.

   **What you should see.** The words `The galaxy computer programs are installed.`
   Docker Desktop is not running.
   On this PC, Docker already starts with Ubuntu.

   **If not.** If the line stops, you should see `Docker Desktop is running on Windows.`
   Quit it and run the host line again.
   If Docker does not start with Ubuntu, add these lines to `/etc/wsl.conf`.

```ini
[boot]
systemd=true
```

   Run `wsl --shutdown` in PowerShell, open Ubuntu, and run the host line again.
   Close Ubuntu and open it again before `setup_room.sh`.
   Otherwise Docker still refuses your user.

<!-- step: wsl-hotspot -->

7. Do not run the Linux hotspot script on this PC.
   Ubuntu inside Windows does not own the Wi-Fi card.
   The script refuses to run.
   At every daycare, the PC and the tablets join `KidsGalaxy`.
   Do not join the daycare Wi-Fi.
   The Windows hotspot is only a spare.
   Its limits are in the travel section.

   **What you should see.** The PC and a tablet both show `KidsGalaxy`.

   **If not.** Turn off guest isolation on the travel router, as in the network section.

<!-- step: wsl-start -->

8. Windows does not open Ubuntu by itself after a restart.
   In an admin PowerShell window, paste the sign-in line the helper printed.

   **What you should see.** The words `The start task is in place.`
   The next time you sign in to Windows, the galaxy program starts.

   **If not.** Open Ubuntu once before this line, so Windows can see the file.
   The task is safe to run again.
   If Windows asks for permission at sign-in, choose Yes.

<!-- step: wsl-wall -->

9. Plug the projector into the HDMI port.
   Press the Windows key and P together.
   Choose `Second screen only` for the show.
   In Ubuntu, paste this line.

```bash
bash scripts/open_projector.sh
```

   Chrome opens full screen on Windows at `http://127.0.0.1:8000/`.
   A desktop shortcut named `Kids Galaxy wall` opens that page in kiosk mode.
   Keep the PC awake. In PowerShell, paste these two lines.

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change monitor-timeout-ac 0
```

   **What you should see.** The wall shows the galaxy, and the plugged-in PC does not sleep.

   **If not.** Open Chrome yourself at `http://127.0.0.1:8000/` and press F11.
   If the picture is on the laptop screen, press the Windows key, Shift, and the Right arrow.

<!-- section: travel -->

## A network you can carry

The galaxy moves between daycares.
A daycare may have no Wi-Fi and no internet.
Use the same address at every site.
That address is `192.168.0.52`.
The tablet apps are built for that address once.
You do not rebuild them when you change rooms.
Use the travel router to keep that address.
The Windows hotspot cannot use it.
Keep the Windows hotspot as a spare only.

<!-- step: travel-router -->

1. Buy a small travel router.
   A GLiNet Opal or a GLiNet Beryl works.
   The Opal model is `GL-SFT1200`.
   The Beryl model is `GL-MT3000`.
   Either one runs from USB-C or a power bank.
   An Opal is often 35 to 50 US dollars.
   A Beryl is often 80 to 110 US dollars.
   Prices change. This is not a store quote.

   **What you should see.** The box lists USB-C power and Wi-Fi.

   **If not.** Any small router that can save one PC address can do this job.

<!-- step: travel-lan -->

2. Plug the router into power.
   Join its first Wi-Fi from the PC.
   Open the admin page.
   On a new GLiNet router that page is often `http://192.168.8.1`.
   Set the LAN address to `192.168.0.1`.
   Set the LAN mask to `255.255.255.0`.
   Turn off any check that needs the internet.
   Turn off a welcome page and a kill switch.
   Leave the internet port empty.

   **What you should see.** The admin page shows LAN `192.168.0.1`.
   The router does not ask for the internet.

   **If not.** Stay on the first admin page and look for LAN or DHCP.

<!-- step: travel-wifi -->

3. Set the Wi-Fi name to `KidsGalaxy`.
   Choose WPA2 or WPA3.
   Make a long password and write it on the paper card.
   Do not copy a password from this guide.

   **What you should see.** The paper card has the Wi-Fi name and the password.

   **If not.** Open the wireless page again and save.

<!-- step: travel-reserve -->

4. On the PC, open PowerShell and paste `getmac /v`.
   Find the Wi-Fi adapter.
   Write its physical address on the paper card.
   In the router, save `192.168.0.52` for that address.
   Ubuntu inside Windows shares the Windows address and the Windows Wi-Fi card.
   You save the Windows card.
   There is no separate Ubuntu card.
   Join the PC to `KidsGalaxy`.
   In Ubuntu, paste `hostname -I`.

   **What you should see.** Ubuntu shows `192.168.0.52`.

   **If not.** Forget other Wi-Fi on the PC so it stays on the travel router.
   Run `wsl --shutdown`, open Ubuntu, and check again.

<!-- step: travel-hotspot -->

5. The Windows mobile hotspot is a spare.
   Its address is always `192.168.137.1`.
   Windows often will not start it when there is no internet to share.
   A fake network card can trick it.
   Do not build that for a daycare.
   The hotspot also turns off when the last tablet leaves.
   Sharing Wi-Fi while the PC is also on Wi-Fi is unreliable.
   Ubuntu may not see that adapter.
   That part still needs a check on this PC.
   The adapter often shows as a public network.
   If it does, set that adapter to Private, as in the firewall step.
   Paste the hotspot plan line that the helper printed.
   That line ends with `-WhatIf` and does not start the hotspot.

   **What you should see.** The plan says the hotspot needs a connection to share.
   A real start with no internet should stop.
   It then tells you to use the travel router.

   **If not.** Use the travel router.
   Do not spend the visit on the hotspot.

<!-- step: travel-cert -->

6. The tablet apps store one address at build time.
   Extra names on the server card do not change that address.
   Build the apps once for `192.168.0.52`.
   Then add spare names to the server card.
   A spare address can still match the card.
   The room card and the tablet cards stay the same.
   In Ubuntu, paste this line.

```bash
bash scripts/production_certs.sh add-addresses --ip 192.168.0.52 --ip 192.168.137.1 --dns kids-galaxy.local
```

   **What you should see.** A line that the room card and the tablet cards were kept.
   The address card covers `192.168.0.52`, `192.168.137.1`, and `kids-galaxy.local`.

   **If not.** Run `bash scripts/setup_room.sh` once so the room card exists.
   Then run the address line again.

<!-- step: travel-password -->

7. A Linux computer that owns a Wi-Fi card can run the hotspot script.
   The script makes a password and prints it.
   Write that password on the paper card.
   The script does not use a password from this guide.
   Ubuntu inside Windows cannot run that hotspot.
   It does not own the Wi-Fi card.
   Use the travel router password on this PC.

   **What you should see.** The paper card has the travel router password.

   **If not.** Do not run the Linux hotspot script on this PC.
   Ubuntu refuses it. Read the password from the router admin page.

<!-- step: travel-arrive -->

8. At a new daycare, do these checks in order.
   Plug in the PC and the projector.
   Plug in the travel router, or power it from the power bank.
   Wait until its Wi-Fi light is steady.
   Join the PC to `KidsGalaxy`.
   Do not join the daycare Wi-Fi.
   Quit Docker Desktop if it is open.
   Open Ubuntu and go to the project folder.
   Paste `hostname -I` and confirm `192.168.0.52`.
   Paste `bash scripts/check_room.sh`.
   Join one tablet to `KidsGalaxy`.
   Open the kid app and send a drawing.
   Open the wall with `bash scripts/open_projector.sh`.

   **What you should see.** The wall shows the new planet.

   **If not.** If setup stops, the PC is on the wrong network or Docker Desktop is running.
   Join `KidsGalaxy` and quit Docker Desktop.
   The tablets keep `192.168.0.52`.

<!-- step: travel-names -->

9. On the manager tablet, open the Planets tab.
   Under Before you leave, tap Erase the names.
   Confirm the question.
   The names are left out of the USB safety copy.

   **What you should see.** The planet names are gone.

   **If not.** Stay on the manager tablet and tap Erase the names again.

<!-- step: travel-pack -->

10. When you pack the case, do these checks.
   Close Chrome on the wall PC.
   Shut down Windows.
   Unplug the projector cable.
   Unplug the router and the power bank.
   Put the paper card, the tablets, the chargers, and the router in the case.
   The tablets keep their apps.
   You do not rebuild them for the next site.

   **What you should see.** The case has the router, the paper card, and both tablets.

   **If not.** Leave a note on the case for the missing piece before the next visit.

<!-- section: specs -->

## Minimum tablet specs

These facts come from the app build.
The kid tablet page repeats them for the person who handles tablets.

<!-- step: specs-android -->

1. The kid app allows Android 8 or newer.
   The build number for that is API 26.
   The app aims at API 36.
   Buy Android 9 or newer when you can.
   Android 9 gives a stronger lock on the shade.

   **What you should see.** Settings, then About tablet, shows Android 9 or newer.

   **If not.** Android 8 can still run the app. Ask a helper if lock mode is too weak.

<!-- step: specs-screen -->

2. The app does not lock the screen size.
   It works upright and sideways.
   A 10 inch screen is easier for small hands.
   An 8 inch screen can work.

   **What you should see.** The drawing page fills the tablet.

   **If not.** Use the larger tablet for the children.

<!-- step: specs-memory -->

3. The build does not set a memory size.
   The room assumption is 3 GB of memory or more.
   A 2 GB tablet can feel tight while a child draws.

   **What you should see.** The tablet box says 3 GB or more.

   **If not.** Prefer another tablet if the box says 2 GB.

<!-- step: specs-play -->

4. The app does not need Google Play Services.
   Do not add a Google account on the kid tablet.
   The Play Store is hidden later by lock mode.

   **What you should see.** The tablet setup lets you skip the account.

   **If not.** Erase the tablet and skip the account. Lock mode will not turn on if an account is present.

<!-- step: specs-wifi -->

5. The app does not require a Wi-Fi band.
   2.4 GHz and 5 GHz both work.
   The tablet must stay on the same network as the computer.

   **What you should see.** The tablet Wi-Fi name matches the paper card.

   **If not.** Join `KidsGalaxy` before you turn on lock mode.

<!-- step: specs-fire -->

6. An Amazon Fire tablet is not the supported kid tablet.
   The drawing app can install, because Play Services are not required.
   Lock mode on Fire OS is not promised.
   Prefer a Lenovo Tab or a Samsung Galaxy Tab.
   If the lock command fails, do not use that Fire tablet for children.

   **What you should see.** The tablet is a normal Android tablet, not a Fire tablet.

   **If not.** Read the limits section on the kid tablet page before you rely on a Fire tablet.

<!-- section: computer -->

## Prepare the galaxy computer

About 40 minutes the first time.

<!-- step: computer-linux -->

1. Join `KidsGalaxy` on the PC.
   Quit Docker Desktop, and leave it closed.
   Open Ubuntu. The name on the line is `omega`.

   **What you should see.** The name `omega`.

   **If not.** Click Start, type Ubuntu, and open that app.

<!-- step: computer-packages -->

2. Go to the project folder, then paste the host line.

```bash
cd /home/omega/kids-galaxy-projector && bash scripts/setup_host.sh
```

   Type the Ubuntu password for `omega` if it asks.
   You will not see the letters.

   **What you should see.** The words `The galaxy computer programs are installed.`

   **If not.** If Docker Desktop is running, the line stops.
   You should see `Docker Desktop is running on Windows.`
   Quit it and run the line again.

<!-- step: computer-login -->

3. Close Ubuntu and open it again.
   This lets `omega` use Docker.

   **What you should see.** The name `omega` is back.

   **If not.** Restart the PC, sign in, and open Ubuntu again.

<!-- step: computer-setup -->

4. Go to the project folder again, then paste the room line.

```bash
cd /home/omega/kids-galaxy-projector && bash scripts/setup_room.sh
```

   Wait. The first run can take several minutes.

   **What you should see.** The words `The galaxy computer is running.`
   You should also see `https://192.168.0.52:8443`.

   **If not.** If the PC is not at `192.168.0.52`, setup stops and keeps that address.
   Join `KidsGalaxy` and run the line again.

<!-- fix: computer -->

> **If this does not work**
>
> 1. If Docker Desktop is running, quit it and run the host line again.
> 2. If the address is not `192.168.0.52`, join the travel router.
> 3. Do not change the address unless you mean to move the room.
> 4. A helper uses `CHANGE_ADDRESS=1` and a new `SERVER_IP`, then builds the apps again.

<!-- section: docker -->

## The galaxy program image

The computer builds the program. It does not download a public copy.

<!-- step: docker-build -->

1. The setup line in the previous section builds the image.
   The image name is `kids-galaxy-houston:room`.
   The tablet door uses the nginx image named `nginx:stable-alpine`.
   The first setup and an update need the internet.
   After that, the room starts without it.

   **What you should see.** The setup line ends with the running message.
   Without internet it also says `Starting the copy that is already on this computer.`
   That is normal.

   **If not.** Run `bash scripts/check_room.sh` and read the last lines.

<!-- step: docker-tag -->

2. Leave the image name as `room`.
   An update keeps the previous image under the name `previous`.

   **What you should see.** You do not need to type an image name during setup.

   **If not.** Ask a helper before you rename images.

<!-- step: docker-health -->

3. Paste this line.

```bash
bash scripts/check_room.sh
```

   **What you should see.** The words `The room check passed.`
   A line that says `Look soon` is a warning, not a failure.

   **If not.** Run `bash scripts/setup_room.sh` again.

<!-- section: certificates -->

## Make the ID cards

Setup already makes the first cards.
This section is how you look at them.

<!-- step: cert-init -->

1. Paste this line if you need to make the cards again.

```bash
bash scripts/production_certs.sh init
```

   A second run keeps the room card.
   The first kid card is named `kid-1`.
   The first grown-up card is named `manager-1`.
   Cards last 825 days unless a helper changes that.

   **What you should see.** The words `ID cards are ready` and an address.

   **If not.** Join the Wi-Fi so the computer has an address, then run the line again.

<!-- step: cert-password -->

2. The password file stays on the computer.
   The path is `houston/certs/p12-password`.
   Do not email it.
   Do not read it aloud near children.

   **What you should see.** The file is present after init. You do not need to open it.

   **If not.** Run the init line again.

<!-- step: cert-list -->

3. Paste this line.

```bash
bash scripts/production_certs.sh list
```

   **What you should see.** `kid-1` and `manager-1`, each with a date.

   **If not.** Run the init line, then the list line.

<!-- section: renew -->

## Renew a card

<!-- step: renew-when -->

1. Run the room check once a month.
   If it says the address card expires within 30 days, renew it.
   Tablet cards stay valid when only the address card is renewed.
   The check also says when a tablet card is about to end.
   A manager tablet linked with a QR code has one year. A kid tablet has two.
   Link that tablet again before the date.
   After the date, the tablet itself says that it is no longer linked.

   **What you should see.** The room check says the address card is in date.

   **If not.** Do the next step.

<!-- step: renew-server -->

2. Paste this line when the address card is near its date.
   The address stays `192.168.0.52`.

```bash
NEW_CERTIFICATES=1 bash scripts/setup_room.sh
```

   Do not build the tablet apps again for this renewal.
   To move the room on purpose, a helper uses `CHANGE_ADDRESS=1` and a new `SERVER_IP`.
   Then build the tablet apps again.

   **What you should see.** The running message, and the same address `192.168.0.52`.

   **If not.** Check the paper card and the travel router reservation.

<!-- step: renew-crl -->

3. Paste this line if the room check asks you to refresh the cancel list.

```bash
bash scripts/production_certs.sh renew-crl
```

   **What you should see.** The words `The cancel list is up to date.`

   **If not.** Run the init line, then this line again.

<!-- section: lost -->

## Cancel a lost tablet

Do this the same day a kid tablet is missing.

<!-- step: lost-name -->

1. Read the name on the tape on the case.
   Example: `kid-1`.

   **What you should see.** A short name with letters, numbers, or dashes.

   **If not.** Run the list command in the ID card section.

<!-- step: lost-command -->

2. Paste this line with the real name.

```bash
bash scripts/production_certs.sh revoke-tablet --name kid-1
```

   **What you should see.** The words `The card for kid-1 is cancelled.`
   The next line says the tablet door was restarted.

   **If not.** Check the name with the list command and run the line again.

<!-- step: lost-rebuild -->

3. Do not give that tablet to children again.
   When you have a replacement, use the kid tablet page.
   The replace command builds a new card.

   **What you should see.** The list command shows the old name as cancelled.

   **If not.** Run the cancel line again. A second run is safe.

<!-- fix: lost -->

> **If this does not work**
>
> 1. Run `bash scripts/production_certs.sh list`.
> 2. Use the name from that list.
> 3. Ask a helper if the tablet door did not restart.

<!-- section: qr-pair -->

## Add a tablet with QR codes

A tablet or an Android phone gets everything from two codes, for the Wi-Fi and the app.
The app then finds the room by itself.
No USB cable and no Internet are needed.

The locked kid-tablet mode is different. `provision_kid_tablet.sh` still needs
a factory reset and a USB cable.

<!-- step: qr-files -->

1. Both tablet apps come with the room. The Windows installer brings them.
   In Ubuntu, the install and the update fetch them. If one is missing, paste this line.

```bash
bash scripts/get_app_files.sh
```

   A room that signs its own apps uses `bash scripts/build_tablets.sh --share` instead.

   **What you should see.** The words `Both tablet apps are ready to share.`

   **If not.** This line needs the internet. Try again at home, before the visit.

<!-- step: qr-setup -->

2. For the first tablet, open `http://127.0.0.1:8000/setup` on the galaxy computer.
   Its first step asks for the name, the time zone and the province of the room.
   The wall shows the holidays of that province.
   Then go to the step Manager tablet.
   Choose Link the manager tablet.

   **What you should see.** Three steps side by side: Join the Wi-Fi, Get the app, Link it to the room.

   **If not.** If a manager tablet is linked already, that button is gone. Step 6 adds a tablet from that one.

<!-- step: qr-wifi -->

3. Type the name and the password of the Wi-Fi, then choose Show the code.
   The computer remembers them for the next tablet.
   Scan the first code with the camera of the tablet.

   **What you should see.** The tablet joins the Wi-Fi of the room.

   **If not.** Join the Wi-Fi by hand. If the tablet says that there is no Internet, stay connected.

<!-- step: qr-app -->

4. Choose Share the app and scan the second code with the camera.
   A page opens on the tablet. Press Download the app and follow its three steps.
   Android asks once if the browser may install apps. Allow it.

   **What you should see.** Kids Galaxy Manager is in the app list.

   **If not.** The link closes after 10 minutes. Choose Share the app again.
   If the computer says that a file is missing, do the first step again.

<!-- step: qr-link -->

5. Open the app on the tablet. It finds the room by itself and shows a number.
   Compare it with the number in the third step on the computer. If it is the same, choose Allow.

   **What you should see.** The page says that the tablet is linked.

   **If not.** Keep the page open: a tablet can only ask while it is.
   If the tablet finds nothing, choose Show the code. Tap Scan the QR code on the tablet and scan it.
   If the numbers are different, choose No, refuse.

<!-- step: qr-later -->

6. Add later tablets from a manager tablet, or from the manager page of the computer.
   Choose Tablets, then Add a tablet. The three steps are the same.
   The manager tablet shows the number too. Compare it there and choose Allow.

   **What you should see.** The new tablet is in the list.

   **If not.** If the manager tablet shows only the step Link it to the room, the computer has an older version. Update it.
   If the manager tablet shows no number, its app is older. Use Show the code, or update the app.

The codes never appear on the projector wall.

On native Windows there is no Ubuntu. On a fresh room, open `/setup` and link the manager tablet. After that, use Link a tablet in the Start menu. Windows asks for administrator approval. Anyone at the room computer can open `/setup`. After a manager exists, pairing needs that approval. The tablet door still needs a room card.

<!-- section: tablets -->

## Sign and install the apps

About 40 minutes the first time.
A later kid tablet uses the replace command.

<!-- step: tablets-key -->

1. Paste this line.

```bash
bash scripts/create_tablet_keystore.sh
```

   **What you should see.** The words `The app key is ready.`
   A second run says the key was left in place.

   **If not.** Install Java or Android Studio, then run the line again.

<!-- step: tablets-build -->

2. Paste this line.

```bash
bash scripts/build_tablets.sh
```

   **What you should see.** The words `BUILD SUCCESSFUL`.

   **If not.** If Android tools are missing, a helper must install Android Studio.

<!-- step: tablets-kid -->

3. Erase the kid tablet.
   Skip every account.
   Turn on USB debugging, as in the install guide.
   Plug it in alone.
   Share it with Ubuntu before this line. Ubuntu cannot see the cable by itself.
   Paste this line.

```bash
bash scripts/prepare_kid_tablet.sh
```

   **What you should see.** The drawing app fills the screen.
   The line also prints how many seconds it took.

   **If not.** If the line says no tablet is ready, repeat the USB share steps.
   Then erase the tablet again if an account is still on it.

<!-- step: tablets-manager -->

4. Unplug the kid tablet.
   Plug in the manager tablet.
   Do not erase it unless you want to.
   Paste this line.

```bash
bash scripts/prepare_manager_tablet.sh
```

   **What you should see.** Kids Galaxy Manager is in the app list.
   This tablet is not locked.

   **If not.** Tap Allow on the tablet and use a data cable.

<!-- section: first-run -->

## First-run checks

<!-- step: first-check -->

1. Paste this line on the galaxy computer.

```bash
bash scripts/check_room.sh
```

   **What you should see.** `The room check passed.`

   **If not.** Run `bash scripts/setup_room.sh`, then the check again.

<!-- step: first-sky -->

2. Paste this line.

```bash
bash scripts/open_projector.sh
```

   Press F11.

   **What you should see.** A dark sky and the waiting words on the wall.

   **If not.** Check HDMI and the projector source button.

<!-- step: first-planet -->

3. On the kid tablet, draw a mark and tap Launch.

   **What you should see.** The planet appears on the wall.

   **If not.** Use the troubleshooting guide. Check the Wi-Fi name first.

<!-- step: first-reboot -->

4. Restart the kid tablet with the power menu.
   Wait until it is back.

   **What you should see.** The drawing app is open again. You do not pick the room.

   **If not.** Read the boot section on the kid tablet page.

<!-- section: backup -->

## Make a safety copy

Do this after the first planet works.
Do it again once a week.

<!-- step: backup-run -->

1. Paste this line.

```bash
BACKUP_PASSPHRASE=choose-a-secret bash scripts/backup_room.sh
```

   **What you should see.** A path that ends in `.tar.gz.gpg`.
   Keep the secret off the USB stick.

   **If not.** Run setup once, then this line again.

<!-- step: backup-usb -->

2. Plug in the USB stick.
   Copy the `.tar.gz.gpg` file and the `.sha256` file beside it onto the stick.
   Unplug the stick.

   **What you should see.** Both files are on the stick.

   **If not.** Copy both files. The check file must stay beside the copy.

<!-- step: backup-drawer -->

3. Put the stick in the locked drawer.
   The copy contains ID cards and the app key.
   Do not email it.

   **What you should see.** The stick is in the drawer, not in a bag by the door.

   **If not.** Move it before children arrive.

<!-- section: restore -->

## Put a safety copy back

<!-- step: restore-from -->

1. Plug in the USB stick.
   Paste this line with the real file name.

```bash
BACKUP_PASSPHRASE=choose-a-secret bash scripts/restore_room.sh --from /media/usb/kids-galaxy-DATE.tar.gz.gpg
```

   **What you should see.** The words `The files are back.`

   **If not.** Check the file name. If it says the check failed, do not use that copy.

<!-- step: restore-start -->

2. Paste this line.

```bash
bash scripts/setup_room.sh
```

   **What you should see.** The running message.

   **If not.** Run the room check and read the last lines.

<!-- step: restore-check -->

3. Open the wall page and look for the old planets.

   **What you should see.** Planets from before the copy are on the wall.

   **If not.** Confirm you restored the latest copy, not an older one.

<!-- section: update -->

## Update the room

<!-- step: update-version -->

1. Make a safety copy first, as in the section above.
   Then look at the page of the [newest version](https://github.com/Leon-Barriault/kids-galaxy-projector/releases/latest). It says what is new.
   Its name is at the top, such as `v1.6.0`.
   Paste this line with that name.

```bash
bash scripts/update_room.sh --version v1.6.0
```

   **What you should see.** The room check passed at the end.

   **If not.** A room of version 1.3.0 stops once, and the old program goes on. Do the next step.
   In any other room, the command puts the previous program back. Read its last lines.

<!-- step: update-rebuild -->

2. Use this line when the update says `This room comes from version 1.3.0`.
   A helper also uses it when the files on the computer are already the right ones.

```bash
bash scripts/update_room.sh --rebuild
```

   **What you should see.** The same passed check.

   **If not.** Run the rollback command in the next section.

<!-- step: update-see -->

3. Look at the wall after the update.
   Send one planet from the kid tablet.

   **What you should see.** The planet still appears.

   **If not.** Roll back, then ask a helper.

<!-- section: rollback -->

## Go back to the previous program

<!-- step: rollback-run -->

1. Paste this line.

```bash
bash scripts/rollback_room.sh
```

   **What you should see.** The words `The previous program is running.`
   Then the room check passed.

   **If not.** If it says there is no older copy, ask a helper. Do not keep updating.

<!-- step: rollback-see -->

2. Look at the wall.

   **What you should see.** The sky is back. Old planets are still there.

   **If not.** Run the room check. Planets live in the safety copy if the disk was replaced.

<!-- section: watch -->

## What to look at

<!-- step: watch-check -->

1. Each week, paste this line.

```bash
bash scripts/check_room.sh
```

   **What you should see.** `The room check passed.`

   **If not.** Follow the line that failed. Setup, renew, or disk space are the usual fixes.

<!-- step: watch-logs -->

2. If the check fails, paste this line.

```bash
docker compose -f docker-compose.secure.yml logs --tail 40
```

   **What you should see.** Recent lines. Ask a helper if the same error repeats.

   **If not.** A helper can read the lines. You do not need to fix code.

<!-- step: watch-disk -->

3. Read the free-space line in the room check.
   Make a safety copy before the disk is almost full.
   The room keeps up to 30 planets.

   **What you should see.** Free space is not described as almost full.

   **If not.** Ask a helper to free space after a safety copy.

<!-- section: golive -->

## Go-live checklist

Do these in order on the day children will use the room.

<!-- step: golive-paper -->

1. The paper card has the Wi-Fi name, the computer address, and port `8443`.

   **What you should see.** You can read the address without opening Terminal.

   **If not.** Fill the card before children arrive.

<!-- step: golive-check -->

2. Run `bash scripts/check_room.sh`.

   **What you should see.** `The room check passed.`

   **If not.** Do not go live. Fix the failed line first.

<!-- step: golive-lock -->

3. On the kid tablet, press Home.

   **What you should see.** The drawing app stays open.

   **If not.** Run `bash scripts/prepare_kid_tablet.sh` again on an erased tablet.

<!-- step: golive-manager -->

4. Open the manager app.

   **What you should see.** You can leave the app. It is not locked.

   **If not.** You plugged in the kid tablet by mistake. Set up the manager tablet again.

<!-- step: golive-planet -->

5. Launch one planet.

   **What you should see.** It appears on the wall.

   **If not.** Use the troubleshooting guide.

<!-- step: golive-backup -->

6. Make a safety copy, as in the section Make a safety copy. Copy both files to the USB stick.

   **What you should see.** The stick is in the locked drawer.

   **If not.** Do that before you call the room ready.

<!-- step: golive-case -->

7. The kid tablet has the case and the screen protector on.
   The name is on tape on the case.

   **What you should see.** The lip stands above the glass.

   **If not.** Stop and fit the case. Read the kid tablet page.

<!-- step: golive-reboot -->

8. Restart the kid tablet once.

   **What you should see.** The drawing app comes back by itself.

   **If not.** Read the boot section on the kid tablet page before go-live.

<!-- section: kid -->

## The kid tablet

Young children will hold this tablet.
The next page is the one to print for them.

<!-- step: kid-page -->

1. Read `docs/user/en/kid-tablet.md` before the first child uses the tablet.
   It covers the case, lock mode, charging, drops, and a replacement.

   **What you should see.** You can follow that page without this one open.

   **If not.** Do the case and lock steps there before go-live.

<!-- step: kid-replace -->

2. To replace a lost or broken kid tablet, erase the new one and paste this line with the real names.

```bash
bash scripts/replace_kid_tablet.sh --name kid-2 --old-name kid-1
```

   **What you should see.** The drawing app fills the new tablet.
   The command prints how many seconds it took.

   **If not.** The first build can take about 30 minutes. A later one is shorter. Read the kid tablet page.
