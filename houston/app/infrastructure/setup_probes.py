"""Read LAN, discovery, firewall, and certificate facts for the setup wizard.

Windows firewall checks call PowerShell. Linux and a failed Windows query stay
safe: they report a status the page can explain, and they never raise.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable

from app.domain.galaxy import GALAXY_MDNS_ALIAS, GALAXY_MDNS_HOSTNAME
from app.domain.setup_wizard import FirewallFacts, FirewallStatus, NetworkFacts
from app.infrastructure.lan_address import lan_address
from app.ports import FirewallProbe, NetworkProbe

FIREWALL_RULE_NAMES = ("KidsGalaxy-TabletDoor", "KidsGalaxy-FindRoom")
_QUERY_TIMEOUT_SECONDS = 8


class LocalNetworkProbe(NetworkProbe):
    def __init__(
        self,
        *,
        advertise: bool,
        authorization_enabled: bool,
        port: int,
        lan_ip: Callable[[], str | None] = lan_address,
    ):
        self._advertise = advertise
        self._authorization_enabled = authorization_enabled
        self._port = port
        self._lan_ip = lan_ip

    def facts(self) -> NetworkFacts:
        secure = self._authorization_enabled
        return NetworkFacts(
            lan_ipv4=self._lan_ip(),
            mdns_advertising=self._advertise,
            mdns_names=(GALAXY_MDNS_HOSTNAME, GALAXY_MDNS_ALIAS),
            tablet_port=8443 if secure else self._port,
            tablet_scheme="https" if secure else "http",
        )


class LocalFirewallProbe(FirewallProbe):
    def facts(self) -> FirewallFacts:
        if os.name != "nt":
            return FirewallFacts(FirewallStatus.NOT_WINDOWS, "setupFirewallLinux")
        return _windows_firewall_facts()


def _windows_firewall_facts() -> FirewallFacts:
    profiles = _powershell_json(
        "Get-NetConnectionProfile | Select-Object "
        "@{n='NetworkCategory';e={$_.NetworkCategory.ToString()}},"
        "@{n='IPv4Connectivity';e={$_.IPv4Connectivity.ToString()}}"
    )
    if _has_public_profile(profiles):
        return FirewallFacts(FirewallStatus.PUBLIC_NETWORK, "setupFirewallPublic")
    rules = _powershell_json(
        "Get-NetFirewallRule -Name 'KidsGalaxy-TabletDoor','KidsGalaxy-FindRoom' "
        "| Select-Object Name,"
        "@{n='Enabled';e={$_.Enabled.ToString()}},"
        "@{n='Profile';e={$_.Profile.ToString()}},"
        "@{n='Action';e={$_.Action.ToString()}}"
    )
    if _private_rules_ready(rules):
        return FirewallFacts(FirewallStatus.PRIVATE_READY, "setupFirewallReady")
    if rules is None:
        return FirewallFacts(FirewallStatus.UNKNOWN, "setupFirewallUnknown")
    return FirewallFacts(FirewallStatus.RULE_MISSING, "setupFirewallMissing")


def _has_public_profile(profiles: object) -> bool:
    for item in _as_list(profiles):
        if not isinstance(item, dict):
            continue
        if _is_public_category(item.get("NetworkCategory")) and not _is_disconnected(
            item.get("IPv4Connectivity")
        ):
            return True
    return False


def _private_rules_ready(rules: object) -> bool:
    found = {str(item.get("Name")): item for item in _as_list(rules) if isinstance(item, dict)}
    for name in FIREWALL_RULE_NAMES:
        item = found.get(name)
        if item is None:
            return False
        if not _rule_enabled(item.get("Enabled")):
            return False
        if not _private_profile(item.get("Profile")):
            return False
        if not _allow_action(item.get("Action")):
            return False
    return True


def _token(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _is_public_category(value: object) -> bool:
    # Windows PowerShell 5.1 ConvertTo-Json writes NetworkCategory Public as 0.
    return _token(value) in {"Public", "0"}


def _is_disconnected(value: object) -> bool:
    # IPv4Connectivity Disconnected is 0 when ConvertTo-Json writes the enum.
    return _token(value) in {"Disconnected", "0"}


def _rule_enabled(value: object) -> bool:
    if value is True:
        return True
    return _token(value) in {"True", "true", "1"}


def _private_profile(value: object) -> bool:
    text = _token(value)
    if "Private" in text or text in {"Any", "0"}:
        return True
    try:
        number = int(text)
    except ValueError:
        return False
    # Profile Private is 2; Any is 0. Domain is 1, Public is 4.
    return number == 0 or (number & 2) != 0


def _allow_action(value: object) -> bool:
    return _token(value) in {"Allow", "2"}


def _as_list(value: object) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _powershell_json(command: str) -> object:
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command + " | ConvertTo-Json -Compress",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=_QUERY_TIMEOUT_SECONDS,
            creationflags=flags,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0 or not completed.stdout.strip():
        return None
    try:
        return json.loads(completed.stdout)
    except ValueError:
        return None
