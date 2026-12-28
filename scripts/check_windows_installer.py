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
FIREWALL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-firewall.ps1"
PACKAGE = ROOT / "scripts" / "windows" / "kids-galaxy-houston-package.ps1"
INSTALL = ROOT / "scripts" / "windows" / "kids-galaxy-houston-install.ps1"


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def main() -> None:
    pins = json.loads(read(PINS))
    for name in ("python", "winsw", "nginx", "openssl", "innoSetup", "getPip"):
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
        "CurStepChanged",
        "http://127.0.0.1:8000/setup",
        'Name: "english"',
        'Name: "french"',
        "skipifsilent",
    ):
        if needle not in iss:
            fail(f"KidsGalaxyServer.iss is missing {needle}")
    if "INSECURE_DEV" in iss:
        fail("the installer must not turn on INSECURE_DEV")

    houston = read(HOUSTON_XML)
    if "--host 127.0.0.1" not in houston:
        fail("Houston must stay on loopback")
    if "AUTHORIZATION_ENABLED" not in houston or "true" not in houston:
        fail("Houston must keep authorization on")
    if "INSECURE_DEV" in houston:
        fail("the Houston service must not set INSECURE_DEV")
    for token in ("@@UPLOAD_DIR@@", "@@STATE_DIR@@", "@@CERT_DIR@@"):
        if token not in houston:
            fail(f"Houston service XML is missing {token}")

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

    install = read(INSTALL)
    if "KidsGalaxy" not in install:
        fail("install script must use the ProgramData KidsGalaxy folder")
    if "INSECURE_DEV" in install:
        fail("install must not enable INSECURE_DEV")

    print("Native Windows installer contract holds.")


if __name__ == "__main__":
    main()
