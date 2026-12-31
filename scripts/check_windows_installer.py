#!/usr/bin/env python3
"""Hold the native Windows installer contract on Linux and Windows.

The setup executable is built on windows-latest. This check reads the
repository files so a path, pin, or firewall mistake fails before that job.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging" / "windows"
PINS = PACKAGING / "pins.json"
ISS = PACKAGING / "KidsGalaxyServer.iss"
HOUSTON_XML = PACKAGING / "KidsGalaxyHouston.xml"
GATEWAY_XML = PACKAGING / "KidsGalaxyGateway.xml"
NGINX = PACKAGING / "nginx-kids-galaxy.conf"
ICON = PACKAGING / "kids-galaxy.ico"
HOST_PROJECT = PACKAGING / "setup-host" / "KidsGalaxySetupHost.csproj"
HOST_CODE = PACKAGING / "setup-host" / "Program.cs"
HOST_LINKS = PACKAGING / "setup-host" / "RoomLink.cs"
HOST_CONFIG = PACKAGING / "setup-host" / "App.config"
HIDDEN_PROJECT = PACKAGING / "hidden-host" / "KidsGalaxyHidden.csproj"
HIDDEN_CODE = PACKAGING / "hidden-host" / "Program.cs"
FIREWALL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-firewall.ps1"
PACKAGE = ROOT / "scripts" / "windows" / "kids-galaxy-houston-package.ps1"
INSTALL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-install.ps1"
CERTS = ROOT / "scripts" / "windows" / "kids-galaxy-houston-certs.ps1"
OPENSSL_CNF = PACKAGING / "openssl.cnf"
OPEN_SETUP = ROOT / "scripts" / "windows" / "kids-galaxy-houston-open-setup.ps1"
COMMON = ROOT / "scripts" / "windows" / "kids-galaxy-houston-common.ps1"
UNINSTALL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-uninstall.ps1"
STOP = ROOT / "scripts" / "windows" / "kids-galaxy-houston-stop.ps1"
START = ROOT / "scripts" / "windows" / "kids-galaxy-houston-start.ps1"
TRAY = ROOT / "scripts" / "windows" / "kids-galaxy-houston-tray.ps1"
ACL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-acl.ps1"
OPEN_MANAGER = ROOT / "scripts" / "windows" / "kids-galaxy-houston-open-manager.ps1"
WORKFLOW = ROOT / ".github" / "workflows" / "windows-installer.yml"
RELEASE = ROOT / ".github" / "workflows" / "publish-windows-installer.yml"
RELEASES = "https://github.com/Leon-Barriault/kids-galaxy-projector/releases"
# The installer of the newest version. GitHub moves this address along with every version.
DOWNLOAD = f"{RELEASES}/latest/download/KidsGalaxyServer-Setup.exe"
DOWNLOAD_PAGES = ("README.md", "README.fr.md", "docs/user/en/windows.md", "docs/user/fr/windows.md")
# Where main puts its tested installer between two versions.
ADDRESS = "windows-installer"
NEWEST = f"{RELEASES}/download/{ADDRESS}/KidsGalaxyServer-Setup.exe"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8-sig")


SHIPPED_SCRIPTS = (
    "kids-galaxy-houston-common.ps1",
    "kids-galaxy-houston-certs.ps1",
    "kids-galaxy-houston-firewall.ps1",
    "kids-galaxy-houston-install.ps1",
    "kids-galaxy-houston-uninstall.ps1",
    "kids-galaxy-houston-open-setup.ps1",
    "kids-galaxy-houston-enroll.ps1",
    "kids-galaxy-houston-forget-pin.ps1",
    "kids-galaxy-houston-open-wall.ps1",
    "kids-galaxy-houston-open-manager.ps1",
    "kids-galaxy-houston-status.ps1",
    "kids-galaxy-houston-start.ps1",
    "kids-galaxy-houston-stop.ps1",
    "kids-galaxy-houston-tray.ps1",
    "kids-galaxy-houston-acl.ps1",
)
UTF8_BOM = b"\xef\xbb\xbf"
ACCOUNT_NAME = (
    "NT AUTHORITY\\",
    "NT AUTHORITY/",
    "BUILTIN\\",
    "BUILTIN/",
    "AUTORITE NT\\",
    "AUTORITE NT/",
)
WINDOWS_CODE_GLOBS = (
    "scripts/windows/*.ps1",
    "scripts/windows/*.psm1",
    "scripts/windows/*.psd1",
    "scripts/*.ps1",
    "packaging/windows/*.iss",
    "packaging/windows/*.xml",
    ".github/workflows/windows-installer.yml",
    ".github/workflows/windows-scripts-ci.yml",
    ".github/workflows/publish-windows-installer.yml",
)


def windows_code_files() -> list[Path]:
    files: list[Path] = []
    for pattern in WINDOWS_CODE_GLOBS:
        files.extend(sorted(ROOT.glob(pattern)))
    return files


def uncommented_windows_code(path: Path, text: str) -> str:
    suffix = path.suffix.lower()
    kept: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if suffix in {".ps1", ".psm1", ".psd1", ".yml"} and stripped.startswith("#"):
            continue
        if suffix == ".iss" and stripped.startswith(";"):
            continue
        if "-match" in line or "-notmatch" in line:
            continue
        kept.append(line)
    return "\n".join(kept)


def check_windows_account_sids() -> None:
    for path in windows_code_files():
        text = uncommented_windows_code(path, path.read_text(encoding="utf-8-sig"))
        relative = path.relative_to(ROOT)
        for needle in ACCOUNT_NAME:
            if needle in text:
                fail(f"{relative} uses the account name {needle!r} instead of a SID")
        if path.suffix.lower() in {".ps1", ".psm1", ".psd1", ".yml"}:
            if "Everyone" in text:
                fail(f"{relative} uses Everyone instead of SID S-1-1-0")
            if "$env:USERNAME" in text and (
                "AccessRule" in text or "icacls" in text.lower()
            ):
                fail(f"{relative} grants access by user name instead of a SID")


def file_has_non_ascii(payload: bytes) -> bool:
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return any(ord(ch) > 127 for ch in text)


def check_windows_powershell_bom() -> None:
    scripts = ROOT / "scripts" / "windows"
    candidates = (
        list(scripts.glob("*.ps1"))
        + list(scripts.glob("*.psm1"))
        + list(scripts.glob("*.psd1"))
        + list((ROOT / "scripts").glob("*.ps1"))
    )
    shipped = {scripts / name for name in SHIPPED_SCRIPTS}
    for path in candidates:
        data = path.read_bytes()
        has_bom = data.startswith(UTF8_BOM)
        payload = data[3:] if has_bom else data
        relative = path.relative_to(ROOT)
        if path in shipped and not has_bom:
            fail(f"{relative} is shipped to Windows PowerShell 5.1 and needs a UTF-8 BOM")
        if file_has_non_ascii(payload) and not has_bom:
            fail(f"{relative} has non-ASCII text and no UTF-8 BOM")
        if has_bom:
            try:
                payload.decode("utf-8")
            except UnicodeDecodeError:
                fail(f"{relative} is not valid UTF-8 after the BOM")


def check_inno_unicode() -> None:
    data = ISS.read_bytes()
    if not data.startswith(UTF8_BOM):
        fail("KidsGalaxyServer.iss must be UTF-8 with BOM so French custom messages stay Unicode")
    text = data.decode("utf-8-sig")
    for needle in (
        "french.StartHouston=Démarrer Houston",
        "french.StopHouston=Arrêter Houston",
        "french.ServiceStatus=État du service et journaux",
        "french.StartTray=Démarrer la barre Houston",
        "french.SetupFailed=L'installation de Kids Galaxy Houston a échoué.",
        "french.FinishedLabel=Kids Galaxy Houston est installé.",
    ):
        if needle not in text:
            fail(f"KidsGalaxyServer.iss is missing Unicode French text: {needle}")
    common = COMMON.read_text(encoding="utf-8-sig")
    if "Houston n'est pas prêt sur cet ordinateur." not in common:
        fail("the shared helpers must keep the French ready string intact")
    for page in ("setup", "wall", "manager"):
        opener = read(ROOT / "scripts" / "windows" / f"kids-galaxy-houston-open-{page}.ps1")
        if "Wait-KidsGalaxyReady" not in opener:
            fail(f"the shortcut for the {page} page must say why it cannot open")


def check_download_link(workflow: str) -> None:
    """Whoever opens the project finds the installer at once, and gets a tested one."""
    for page in DOWNLOAD_PAGES:
        text = read(ROOT / page)
        if DOWNLOAD not in text or f"{DOWNLOAD}.sha256" not in text:
            fail(f"{page} must link to the installer and to its checksum")
    for page in ("README.md", "README.fr.md"):
        if DOWNLOAD not in "\n".join(read(ROOT / page).splitlines()[:15]):
            fail(f"{page} must offer the installer at its top")
        if NEWEST not in read(ROOT / page):
            fail(f"{page} must link to the newest build of main")

    _, _, publish = workflow.partition("\n  publish:\n")
    if f"ADDRESS: {ADDRESS}\n" not in publish:
        fail("the installer of main must be published at the address in the README")
    if "needs: installer\n" not in publish or "needs.installer.result == 'success'" not in publish:
        fail("only an installer that passed its test may be published")
    if "github.event_name == 'push' && github.ref == 'refs/heads/main'" not in publish:
        fail("only main may publish the installer")
    if "contents: write" in workflow.partition("\n  publish:\n")[0]:
        fail("the job that builds a pull request must not be able to publish")


def main() -> None:
    pins = json.loads(read(PINS))
    for name in (
        "python",
        "winsw",
        "nginx",
        "openssl",
        "innoSetup",
        "getPip",
        "webView2",
    ):
        entry = pins.get(name) or {}
        digest = str(entry.get("sha256") or "")
        url = str(entry.get("url") or "")
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            fail(f"{name} is missing a SHA-256 pin")
        if not url.startswith("https://"):
            fail(f"{name} download URL must be https")

    iss = read(ISS)
    for needle in (
        r"DefaultDirName={autopf}\Kids Galaxy\Houston",
        "PrivilegesRequired=admin",
        "kids-galaxy-houston-install.ps1",
        "kids-galaxy-houston-uninstall.ps1",
        "kids-galaxy-houston-open-manager.ps1",
        "kids-galaxy-houston-enroll.ps1",
        'kids-galaxy-houston-forget-pin.ps1"" -Show',
        "kids-galaxy-houston-start.ps1",
        "kids-galaxy-houston-stop.ps1",
        "kids-galaxy-houston-tray.ps1",
        "PrepareToInstall",
        "kids-galaxy-houston-stop.ps1",
        "CurStepChanged",
        "http://127.0.0.1:8000/setup",
        'Name: "english"',
        'Name: "french"',
        "skipifsilent",
        "{commonstartup}",
    ):
        if needle not in iss:
            fail(f"KidsGalaxyServer.iss is missing {needle}")
    if "INSECURE_DEV" in iss:
        fail("the installer must not turn on INSECURE_DEV")
    program_folders = ("python", "houston", "nginx", "openssl", "scripts", "host")
    for section, wanted in (
        ("[InstallDelete]", program_folders),
        ("[UninstallDelete]", (*program_folders, "service")),
    ):
        lines = iss.partition(section)[2].partition("\n[")[0]
        for folder in wanted:
            if f'Type: filesandordirs; Name: "{{app}}\\{folder}"' not in lines:
                fail(f"{section} must remove the old program folder {folder}")
        if "commonappdata" in lines or "ProgramData" in lines:
            fail(f"{section} must never touch the data of the room")
    if not ICON.is_file() or "SetupIconFile=kids-galaxy.ico" not in iss:
        fail("setup must have the icon of the room")
    if iss.count('IconFilename: "{app}\\host\\kids-galaxy.ico"') < 8:
        fail("every shortcut must have the icon of the room")
    if "setup-problem.txt" not in iss:
        fail("a failed setup must tell the reason that the install script wrote")
    for script in ("start", "stop", "status"):
        if f'kids-galaxy-houston-{script}.ps1"" -Show' not in iss:
            fail(f"the shortcut for {script} must show its result")
    if "KidsGalaxyHidden.exe" not in iss:
        fail("the tray and hidden PowerShell steps must start through KidsGalaxyHidden.exe")
    if "WindowStyle Hidden" in iss:
        fail("the installer must not hide PowerShell with -WindowStyle Hidden")
    if iss.count("kids-galaxy-houston-tray.ps1") < 2:
        fail("the Startup shortcut and the finish page must both start the tray")
    if "RaiseException" in iss:
        fail("a failed post-install step must not use RaiseException")
    for needle in (
        "GetCustomSetupExitCode",
        "ShouldSkipPage",
        "PostInstallFailed",
        "english.SetupFailed=",
        "french.SetupFailed=",
        "english.StartTray=",
        "french.StartTray=",
        'Description: "{cm:StartTray}"',
        'Description: "{cm:LaunchSetup}"',
    ):
        if needle not in iss:
            fail(f"KidsGalaxyServer.iss is missing {needle}")
    if "powershell.exe" in iss and 'Flags: postinstall nowait skipifsilent' in iss:
        for line in iss.splitlines():
            if "postinstall" in line and "Filename:" in line and "Description:" not in line:
                fail("every finish-page Run entry needs a Description")

    openssl_cnf = read(OPENSSL_CNF)
    if "activate = 1" not in openssl_cnf:
        fail("the shipped openssl.cnf must activate the default provider")
    if "default_md = sha256" not in openssl_cnf:
        fail("the shipped openssl.cnf must keep SHA-256")

    houston = read(HOUSTON_XML)
    if "--host 127.0.0.1" not in houston:
        fail("Houston must stay on loopback")
    if "AUTHORIZATION_ENABLED" not in houston or "true" not in houston:
        fail("Houston must keep authorization on")
    if "INSECURE_DEV" in houston:
        fail("the Houston service must not set INSECURE_DEV")
    for token in ("@@UPLOAD_DIR@@", "@@STATE_DIR@@", "@@CERT_DIR@@", "@@APPS_DIR@@"):
        if token not in houston:
            fail(f"Houston service XML is missing {token}")
    if 'onfailure action="restart"' not in houston:
        fail("Houston must restart after a service failure")
    if "OPENSSL_CONF" not in houston:
        fail("the Houston service must set OPENSSL_CONF to the shipped config")

    gateway = read(GATEWAY_XML)
    if "KidsGalaxyHouston" not in gateway:
        fail("the tablet door must wait for Houston")

    nginx = read(NGINX)
    if "listen 8443 ssl" not in nginx:
        fail("the Windows gateway must listen on 8443")
    if "location = /setup" not in nginx or "return 404" not in nginx:
        fail("the Windows gateway must hide /setup")
    if "X-Kids-Galaxy-Proxy mtls-gateway" not in nginx:
        fail("the Windows gateway must mark trusted role headers")
    if "access_log off;" not in nginx.split("server {")[0]:
        fail("the Windows gateway must not write a line for each request: nothing limits that file")
    if "error_page 497 = @plain" not in nginx:
        fail("the Windows gateway must let a new phone get its app")

    firewall = read(FIREWALL)
    if "-Profile Private" not in firewall:
        fail("firewall rules must use the Private profile")
    if "Public" in firewall and "stay closed" not in firewall:
        fail("firewall script must keep Public closed")
    if "8443" not in firewall or "5353" not in firewall:
        fail("firewall script must open 8443 and 5353")

    package = read(PACKAGE)
    if "Get-FileHash" not in package or "SHA256" not in package:
        fail("the package script must verify SHA-256")
    if "SupportsShouldProcess" not in package:
        fail("the package script must support -WhatIf")
    if "KIDS_GALAXY_SIGN_PFX" not in package:
        fail("the package script must keep an optional signing hook")
    if "KidsGalaxyServer-Setup.exe.sha256" not in package:
        fail("the package script must write a SHA-256 checksum file")
    if "KidsGalaxySetupHost.csproj" not in package:
        fail("the package script must build the optional WebView2 host")
    if "KidsGalaxyHidden.csproj" not in package:
        fail("the package script must build the windowless KidsGalaxyHidden.exe launcher")
    if "openssl.cnf" not in package:
        fail("the package script must ship openssl.cnf beside openssl.exe")
    if "UTF-8 BOM" not in package:
        fail("the package script must refuse a shipped French script with no UTF-8 BOM")

    certs = read(CERTS)
    if "OPENSSL_CONF" not in certs:
        fail("Windows certificate creation must set OPENSSL_CONF for OpenSSL")
    if "-config" not in certs:
        fail("Windows certificate creation must pass -config to OpenSSL")
    if "Test-KidsGalaxyRoomCertsReady" not in certs:
        fail("certificate creation must detect a partial leftover room card")

    install = read(INSTALL)
    if "KidsGalaxy" not in install:
        fail("install script must use the ProgramData KidsGalaxy folder")
    if "INSECURE_DEV" in install:
        fail("install must not enable INSECURE_DEV")
    if "'@@APPS_DIR@@'" not in install:
        fail("install must tell Houston where the app files are")
    if "kids-galaxy-houston-acl.ps1" not in install:
        fail("install must restrict secret folders")
    if install.find("kids-galaxy-houston-acl.ps1") > install.find("Start-Service"):
        fail("install must lock secret folders before Houston starts")
    if "-RepairAccess" not in install:
        fail("install must repair a locked secret folder before Test-Path")
    if install.find("Start-Transcript") > install.find("-RepairAccess"):
        fail("install must start install.log before repairing a locked secret folder")
    if install.find("-RepairAccess") > install.find("kids-galaxy-houston-certs.ps1"):
        fail("install must repair secret folders before probing the certs folder")
    if "Wait-KidsGalaxyHealth" not in install:
        fail("install must wait for Houston before the tablet door starts")
    if "sc.exe failure" not in install:
        fail("install must set Windows service recovery")
    if "Missing $name" not in install and "were not created" not in install:
        fail("install must refuse an incomplete room card")

    if not 0 < install.find("Wait-KidsGalaxyServiceGone") < install.find("-Action 'install'"):
        fail("install must wait until Windows let go of the old services")
    if not 0 < install.find("Get-KidsGalaxyPortHolder") < install.find("Start-Service"):
        fail("install must say which program holds the ports before Houston starts")
    if not install.find("Test-KidsGalaxyOwnServer") > install.find("Wait-KidsGalaxyHealth"):
        fail("install must not take the answer of another server for its own")
    if "setup-problem.txt" not in install:
        fail("install must leave one readable sentence when it fails")

    uninstall = read(UNINSTALL)
    if "ProgramData" not in uninstall:
        fail("uninstall must keep room data")
    if "Wait-KidsGalaxyServiceGone" not in uninstall:
        fail("uninstall must not end before Windows let go of the services")
    if "Close-KidsGalaxyWindows" not in uninstall:
        fail("uninstall must close the tray and the setup window first")

    if iss.count("MB_YESNO or MB_DEFBUTTON2) = IDYES") != 2 or "{param:ERASEROOM|no}" not in iss:
        fail("the room is erased only after a clear yes")

    stop = read(STOP)
    if "KidsGalaxyGateway" not in stop or "KidsGalaxyHouston" not in stop:
        fail("stop must close the tablet door and Houston")
    if "Wait-KidsGalaxyProgramIdle" not in stop:
        fail("stop must wait until Houston program files are free")
    if "-StartupType Disabled" not in stop or "-StartupType Automatic" not in stop:
        fail("Windows must not start Houston again while setup replaces its files")
    if "or (ResultCode <> 0) then" not in iss or "cm:CouldNotStop" not in iss:
        fail("setup must not remove the files of a Houston that still runs")
    start = read(START)
    if "Wait-KidsGalaxyHealth" not in start:
        fail("start must wait for loopback health")

    tray = read(TRAY)
    if "kids-galaxy-houston-stop.ps1" not in tray:
        fail("the tray must be able to stop Houston")
    if "kids-galaxy-houston-open-manager.ps1" not in tray:
        fail("the tray must open the manager page")
    if "kids-galaxy-houston-enroll.ps1" not in tray:
        fail("the tray must be able to open pairing")
    enroll = read(ROOT / "scripts" / "windows" / "kids-galaxy-houston-enroll.ps1")
    if "Request-KidsGalaxyAdministrator" not in enroll:
        fail("pairing after install must ask for administrator approval")
    if "unlock_setup" not in enroll:
        fail("the Windows pairing script must use the same unlock as the service")
    if "bash" in enroll or "enroll_tablet.sh" in enroll:
        fail("the Windows pairing script must not mention bash or Ubuntu")
    page_opens = enroll.find("kids-galaxy-houston-open-setup.ps1")
    if not 0 < page_opens < enroll.find("Enter this setup code"):
        fail("the page that asks for the setup code must open before the code is shown")
    if "Start-KidsGalaxyHiddenScript" not in tray:
        fail("the tray must relaunch itself without a console window")
    if "WindowStyle Hidden" in tray:
        fail("the tray must not hide PowerShell with -WindowStyle Hidden")
    if "System.Threading.Mutex" not in tray:
        fail("a second tray must close itself")
    if "ShowBalloonTip" not in tray or "Get-KidsGalaxyRoomState" not in tray:
        fail("the tray must tell when Houston is ready and when it stops")

    acl = read(ACL)
    if "*S-1-5-18" not in acl or "*S-1-5-32-544" not in acl:
        fail("secret folders must stay with SYSTEM and Administrators SIDs")
    if "'apps'" not in acl:
        fail("only an administrator may put an app file where tablets get it")
    if "icacls.exe" not in acl:
        fail("secret folders must be locked with icacls")
    if "WindowsIdentity" not in acl or ".User" not in acl:
        fail("secret folders must stay readable by the installing account SID")
    if "GetCurrent().Name" in acl:
        fail("secret folders must not grant the installing account by DOMAIN\\user name")
    if "ErrorActionPreference = 'Continue'" not in acl:
        fail("icacls must not treat Access is denied text as a terminating PowerShell error")
    if "File grants must not" not in acl:
        fail("secret files must receive a file ACE, not only a folder inherit flag")
    if "Get-Acl" in acl or "Set-Acl" in acl:
        fail("secret folders must not depend on the PowerShell Security module")
    if "SetNamedSecurityInfo" not in acl or "S-1-5-32-544" not in acl:
        fail("a locked secret folder must take ownership for Administrators by SID")
    if "/setowner" not in acl or "*S-1-5-32-544" not in acl:
        fail("a locked secret folder must keep an icacls ownership fallback by SID")
    if "SeTakeOwnershipPrivilege" not in acl or "SeRestorePrivilege" not in acl:
        fail("ownership repair must enable SeTakeOwnershipPrivilege and SeRestorePrivilege")
    if "SeBackupPrivilege" not in acl:
        fail("ownership repair must enable SeBackupPrivilege before reading a locked folder")
    if "takeown.exe" in acl.lower() or "takeown " in acl.lower():
        fail("ownership repair must not use takeown or its localized prompt")
    grant_at = acl.find("Grant-KidsGalaxySecretTree -Path $Path")
    inherit_at = acl.find("/inheritance:r")
    if grant_at < 0 or inherit_at < 0 or grant_at > inherit_at:
        fail("secret folders must grant SIDs before inheritance is removed")
    if "RepairAccess" not in acl:
        fail("the ACL script must repair a secret folder that administrators cannot open")

    setup = read(OPEN_SETUP)
    if "KidsGalaxySetupHost.exe" not in setup:
        fail("the wizard shortcut must try the WebView2 host")
    if "127.0.0.1:8000/setup" not in setup:
        fail("the wizard must stay on loopback")
    if "Open-KidsGalaxyDefaultBrowser" not in setup:
        fail("the wizard must open the default browser when WebView2 is missing")

    common = read(COMMON)
    ready = common.partition("function Wait-KidsGalaxyReady")[2].partition("\nfunction ")[0]
    if "Show-KidsGalaxyMessage" not in ready or "install.log" not in ready:
        fail("a page that cannot open must say why, and point to install.log")
    if "KidsGalaxySetupHost.exe" in common:
        fail("WebView2 detection must not treat the host EXE as the runtime")
    if "Open-KidsGalaxyDefaultBrowser" not in common:
        fail("common helpers must open the OS default browser")
    if "KidsGalaxyHealthProbe" not in common:
        fail("health polling must not raise a PowerShell terminating error")
    if "Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health'" in common:
        fail("health polling must not use Invoke-WebRequest")
    if "Waiting for Houston..." not in common or "En attente de Houston..." not in common:
        fail("health polling must log a clean waiting line in English and French")
    if "Write-Output (Get-KidsGalaxyText -English 'Waiting for Houston...'" in common:
        fail("the waiting line must not enter the pipeline of Wait-KidsGalaxyHealth")
    if "Write-Host (Get-KidsGalaxyText -English 'Waiting for Houston...'" not in common:
        fail("the waiting line must be written to the host so a failed wait stays false")
    if "KidsGalaxyHidden.exe" not in common:
        fail("common helpers must start hidden scripts through KidsGalaxyHidden.exe")

    manager = read(OPEN_MANAGER)
    if "127.0.0.1:8000/manager" not in manager:
        fail("the manager shortcut must stay on loopback")

    host_project = read(HOST_PROJECT)
    if "Microsoft.Web.WebView2" not in host_project:
        fail("the setup host must use WebView2")
    if pins["webView2"]["version"] not in host_project:
        fail("the setup host must pin the WebView2 package")

    host_code = read(HOST_CODE)
    if "127.0.0.1:8000/setup" not in host_code:
        fail("the WebView2 host must open the loopback wizard")
    if "RoomLinks.Of" not in host_code or "IsThisComputer" not in read(HOST_LINKS):
        fail("the WebView2 host must refuse pages that are not on this computer")
    if "CreateAsync(null, BrowserFolder)" not in host_code:
        fail("the WebView2 host may not keep its files in Program Files")
    if "LocalApplicationData" not in host_code:
        fail("the WebView2 host must keep its files with the person who sits here")
    if "PerMonitorV2" not in read(HOST_CONFIG):
        fail("the WebView2 host must stay sharp on an enlarged screen")
    if "MessageBox" in host_code:
        fail("the WebView2 host must not show a dialog when the runtime is missing")
    if "OpenSetupInDefaultBrowser" not in host_code:
        fail("the WebView2 host must open the default browser when the runtime is missing")

    hidden_project = read(HIDDEN_PROJECT)
    if "<OutputType>WinExe</OutputType>" not in hidden_project:
        fail("KidsGalaxyHidden.exe must be a windowless WinExe")
    hidden_code = read(HIDDEN_CODE)
    if "CreateNoWindow = true" not in hidden_code:
        fail("KidsGalaxyHidden.exe must start PowerShell with CreateNoWindow")
    if "powershell.exe" not in hidden_code:
        fail("KidsGalaxyHidden.exe must start Windows PowerShell")

    workflow = read(WORKFLOW)
    if "keep-after-upgrade" not in workflow:
        fail("Windows installer CI must prove an upgrade keeps room data")
    if "service recovery" not in workflow.lower() and "recovery" not in workflow:
        fail("Windows installer CI must check service recovery")
    if "OPENSSL_CONF" not in workflow:
        fail("Windows installer CI must unset OPENSSL_CONF before the silent install")
    if "openssl.cnf" not in workflow:
        fail("Windows installer CI must hide a system openssl.cnf before the silent install")
    if "ca.key" not in workflow:
        fail("Windows installer CI must recover from a leftover ca.key")
    if "failed install" not in workflow.lower():
        fail("Windows installer CI must assert a failed post-install aborts setup")
    if "*S-1-5-18" not in workflow or "*S-1-5-32-544" not in workflow:
        fail("Windows installer CI must pass SIDs to icacls")
    if "did not finish within 3 minutes" not in workflow:
        fail("Windows installer CI must time out a hung setup")
    if "Everyone" in workflow:
        fail("Windows installer CI must not pass English account names to icacls")
    if "prêt" not in workflow:
        fail("Windows installer CI must check that French PowerShell text survived the BOM")
    if "inheritance:r" not in workflow or "locked certs" not in workflow.lower():
        fail("Windows installer CI must repair a certs folder with no usable ACEs")
    if "KidsGalaxyHidden.exe" not in workflow:
        fail("Windows installer CI must check the windowless launcher")
    if "KidsGalaxySetupHost.exe" not in workflow or "MainWindowTitle" not in workflow:
        fail("Windows installer CI must open the setup window and read what it shows")
    if "left-over" not in workflow:
        fail("Windows installer CI must check that no file of an old version stays")
    if "setup-problem.txt" not in workflow:
        fail("Windows installer CI must read the reason of a failed setup")
    if "Waiting for Houston" not in workflow and "health-wait" not in workflow:
        fail("Windows installer CI must check that install.log stays quiet while Houston starts")

    check_windows_account_sids()
    check_windows_powershell_bom()
    check_inno_unicode()

    release = read(RELEASE)
    if "KidsGalaxyServer-Setup.exe" not in release:
        fail("the release workflow must publish the setup file")
    if "sha256" not in release.lower():
        fail("the release workflow must publish the checksum")
    if "contents: write" not in release:
        fail("the release workflow needs contents: write to attach assets")

    for name, text in (("CI", workflow), ("the release workflow", release)):
        if "./.github/workflows/app-files.yml" not in text or "path: packaging/windows/apps" not in text:
            fail(f"{name} must put the signed tablet apps in the installer")
    if "kids-galaxy-manager.apk" not in release:
        fail("the release workflow must publish the tablet apps for Ubuntu rooms")
    if "The $($app[0]) app that a phone gets is not the one in the installer" not in workflow:
        fail("Windows installer CI must download both apps as a phone does")

    check_download_link(workflow)

    print("Native Windows installer contract holds.")


if __name__ == "__main__":
    main()
