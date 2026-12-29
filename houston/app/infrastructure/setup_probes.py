"""Read LAN, discovery, firewall, and certificate facts for the setup wizard.

Windows firewall checks call PowerShell. Linux and a failed Windows query stay
safe: they report a status the page can explain, and they never raise.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path

from app.domain.certificate_validity import CertificateValidity
from app.domain.galaxy import GALAXY_MDNS_HOSTNAME
from app.domain.setup_wizard import FirewallFacts, FirewallStatus, NetworkFacts
from app.infrastructure.certificate_validity import (
    CertificateValidityReport,
    inspect_room_certificates,
)
from app.infrastructure.lan_address import lan_address
from app.ports import CertificateInspector, FirewallProbe, NetworkProbe

logger = logging.getLogger("kids-galaxy")

FIREWALL_RULE_NAMES = ("KidsGalaxy-TabletDoor", "KidsGalaxy-FindRoom")
_QUERY_TIMEOUT_SECONDS = 8
#: The page asks every two seconds. Windows takes about as long to tell about its firewall.
_IN_ORDER_SECONDS = 30.0
#: Somebody is repairing it right now, and waits for the page to notice.
_TO_REPAIR_SECONDS = 4.0


def _in_a_thread(work: Callable[[], None]) -> None:
    threading.Thread(target=work, daemon=True).start()


class Remembered[Answer]:
    """A question that takes a while. Only the first caller waits for its answer.

    An old answer is given at once, and a new one is fetched behind it.
    """

    def __init__(
        self,
        look: Callable[[], Answer],
        fresh_for: Callable[[Answer], float],
        now: Callable[[], float] = time.monotonic,
        in_background: Callable[[Callable[[], None]], None] = _in_a_thread,
    ):
        self._look = look
        self._fresh_for = fresh_for
        self._now = now
        self._in_background = in_background
        self._lock = threading.Lock()
        #: The last answer, and when it was asked for.
        self._last: tuple[Answer, float] | None = None

    def __call__(self) -> Answer:
        with self._lock:
            if self._last is None:
                answer = self._look()
                self._last = (answer, self._now())
                return answer
            answer, asked_at = self._last
            if self._now() - asked_at <= self._fresh_for(answer):
                return answer
            # Whoever comes next gets the old answer too, instead of asking again.
            self._last = (answer, self._now())
        self._in_background(self._look_again)
        return answer

    def _look_again(self) -> None:
        try:
            answer = self._look()
        except Exception as error:  # a room keeps its last answer, and asks again later
            logger.warning("Could not check again: %s: %s", type(error).__name__, error)
            return
        with self._lock:
            self._last = (answer, self._now())


def _seconds[Answer](is_in_order: Callable[[Answer], bool]) -> Callable[[Answer], float]:
    return lambda answer: _IN_ORDER_SECONDS if is_in_order(answer) else _TO_REPAIR_SECONDS


class LocalNetworkProbe(NetworkProbe):
    def __init__(
        self,
        *,
        announced: Callable[[], bool],
        authorization_enabled: bool,
        port: int,
        lan_ip: Callable[[], str | None] = lan_address,
    ):
        self._announced = announced
        self._authorization_enabled = authorization_enabled
        self._port = port
        self._lan_ip = lan_ip

    def facts(self) -> NetworkFacts:
        secure = self._authorization_enabled
        return NetworkFacts(
            lan_ipv4=self._lan_ip(),
            mdns_advertising=self._announced(),
            mdns_names=(GALAXY_MDNS_HOSTNAME,),
            tablet_port=8443 if secure else self._port,
            tablet_scheme="https" if secure else "http",
        )


class LocalFirewallProbe(FirewallProbe):
    def facts(self) -> FirewallFacts:
        if os.name != "nt":
            return FirewallFacts(FirewallStatus.NOT_WINDOWS)
        return _windows_firewall_facts()


class RememberedFirewall(FirewallProbe):
    def __init__(self, probe: FirewallProbe, now: Callable[[], float] = time.monotonic):
        in_order = {FirewallStatus.PRIVATE_READY, FirewallStatus.NOT_WINDOWS}
        self._facts = Remembered(
            probe.facts, _seconds(lambda facts: facts.status in in_order), now=now
        )

    def facts(self) -> FirewallFacts:
        return self._facts()


class RememberedCards(CertificateInspector):
    """The room cards for the setup page. Linking a tablet looks at the files themselves."""

    def __init__(self, cert_dir: Path):
        self._report: Remembered[CertificateValidityReport] = Remembered(
            lambda: inspect_room_certificates(cert_dir),
            _seconds(lambda report: report.status is CertificateValidity.VALID),
        )

    def room_certificate_status(self) -> CertificateValidity:
        return self._report().status

    def room_certificate_expires_at(self) -> str | None:
        until = self._report().not_valid_after_utc
        return None if until is None else until.date().isoformat()


def _windows_firewall_facts() -> FirewallFacts:
    profiles = _powershell_json(
        "Get-NetConnectionProfile | Select-Object "
        "@{n='NetworkCategory';e={$_.NetworkCategory.ToString()}},"
        "@{n='IPv4Connectivity';e={$_.IPv4Connectivity.ToString()}}"
    )
    if _has_public_profile(profiles):
        return FirewallFacts(FirewallStatus.PUBLIC_NETWORK)
    rules = _powershell_json(
        "Get-NetFirewallRule -Name 'KidsGalaxy-TabletDoor','KidsGalaxy-FindRoom' "
        "| Select-Object Name,"
        "@{n='Enabled';e={$_.Enabled.ToString()}},"
        "@{n='Profile';e={$_.Profile.ToString()}},"
        "@{n='Action';e={$_.Action.ToString()}}"
    )
    if _private_rules_ready(rules):
        return FirewallFacts(FirewallStatus.PRIVATE_READY)
    if rules is None:
        return FirewallFacts(FirewallStatus.UNKNOWN)
    return FirewallFacts(FirewallStatus.RULE_MISSING)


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
