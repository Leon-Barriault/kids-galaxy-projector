# Native Windows field checklist

Léon walks this list on a real Windows room PC before a room is updated to a tag.
CI builds the installer and runs a silent smoke test. It cannot see the
projector, the tablets, or SmartScreen on that PC.

Record the date, the PC name, and the setup checksum.

## Before the visit

- [ ] `KidsGalaxyServer-Setup.exe` comes from the page of the version that the room gets.
- [ ] The SHA-256 matches `KidsGalaxyServer-Setup.exe.sha256`.
- [ ] If SmartScreen warns, the checksum still matches before anyone runs
      the file.

## Install

- [ ] The installer runs as administrator.
- [ ] Windows shows the number of the version in Settings, Apps, beside Kids Galaxy Houston.
- [ ] The PC does not need Git or another OpenSSL install.
- [ ] On French Windows, setup locks the certs folder and does not stop at icacls.
- [ ] A failed setup does not show the success page. While another galaxy runs in Ubuntu or Docker, setup stops and names port 8000 or 8443.
- [ ] Running setup again after a leftover `ca.key` finishes the install.
- [ ] Running setup again after a locked `certs` folder finishes the install.
- [ ] If WebView2 is missing, the wizard opens in the default browser with no extra dialog.
- [ ] After setup, no empty PowerShell window stays open. One planet stands beside the clock.
- [ ] The setup page opens in its own window, for a person who is not an administrator too. The letters are sharp and the window fits the screen.
- [ ] `install.log` does not show a connection error while Houston is starting.
- [ ] Program files are in `C:\Program Files\Kids Galaxy\Houston\`.
- [ ] Room data is in `%ProgramData%\KidsGalaxy\`.
- [ ] `http://127.0.0.1:8000/health` answers on that PC.
- [ ] `http://127.0.0.1:8000/setup` opens on that PC.
- [ ] A tablet cannot open `/setup` or `/manager`.
- [ ] The firewall rules are Private only. Public stays closed.

## Wizard and daily controls

- [ ] The five wizard steps work in English and in Québec French.
- [ ] The name typed in step 1 is the name that a tablet shows within a minute.
- [ ] Step 2 says that the network is Public when it is, and notices within seconds when Windows is set to Private.
- [ ] On a fresh room, Link the manager tablet on `/setup` opens the three steps. The page never mentions Ubuntu or bash.
- [ ] After a manager tablet is linked, Start Menu and the tray open Link a tablet, and Windows asks for administrator approval.
- [ ] A desktop browser on `https://<room>:8443` sees that the door is only for linked tablets.
- [ ] The box with the setup code stays in front of the page until it is closed.
- [ ] Start Menu shortcuts open the wizard, the wall, and the manager page.
- [ ] With the projector connected and Extend chosen, the wall opens on the projector, full screen. The link in the setup window does the same.
- [ ] While the network is Public, the link in the setup window opens the network settings of Windows.
- [ ] French shortcut messages keep their accents, such as prêt.
- [ ] The tray opens those pages and can start and stop Houston. It says when Houston is ready and when it is stopped, and the planet turns grey.
- [ ] Service status and logs shows a box that waits for an answer.
- [ ] Stopping Houston lets the wall reconnect after the next start.
- [ ] After a reboot, Houston starts and the wall can open.

## The wall

- [ ] The movement stays smooth with twenty planets, also with a holiday on the wall.
- [ ] When the wall opens, the little moon of a holiday greets for half a minute and leaves. A click on the name of the holiday brings it back.
- [ ] The Sky tab shows the holidays of the province of the room, on the manager page and on the manager tablet.
- [ ] Today only puts the words on the wall. The next morning they are gone.
- [ ] During a visit, the astronaut and the satellite of a planet are whole and sharp. The printed card shows them beside the planet.

## Tablets and upgrade

- [ ] A kid tablet joins on the mTLS door at port 8443.
- [ ] A manager tablet can open the manager tools.
- [ ] Right after setup, with nothing copied by hand, Add a tablet on the manager page shows three codes. An Android phone joins the Wi-Fi, gets the kid app and is linked, without a cable.
- [ ] After Stop sharing, the same link on the phone shows that it is closed.
- [ ] After Remove in the manager tools, the next launch on that kid tablet shows This tablet is no longer linked. A code from Link again brings it back, also on a tablet in lock mode.
- [ ] A second install keeps the planets and the room cards. One planet stands beside the clock afterwards.
- [ ] Uninstall removes the services and the Private firewall rules.
- [ ] Uninstall asks whether to erase the room too. After No, `%ProgramData%\KidsGalaxy\` is in place, and the next setup asks whether to keep that room.
- [ ] After Yes, that folder is gone, and the next setup starts with an empty room.
- [ ] The list of tablets shows manager and kid tablets apart, with the name of each device. Clear this list takes the removed ones away.

## Sign-off

- Date:
- PC:
- Setup SHA-256:
- Result:
