"""Rules for the loopback first-run wizard.

The wizard records language, the room name, timezone, Calm sky, and whether
the adult chose a secure room or home Wi-Fi. It never turns certificate
checks off. Home Wi-Fi is an explicit choice, not a silent downgrade.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from app.domain.errors import ValidationError
from app.domain.galaxy import DEFAULT_NAME, MAX_NAME_LENGTH

DEFAULT_TIMEZONE = "America/Toronto"
ALLOWED_TIMEZONES = (
    "America/St_Johns",
    "America/Halifax",
    "America/Toronto",
    "America/Winnipeg",
    "America/Edmonton",
    "America/Vancouver",
    "America/Whitehorse",
    "UTC",
)


class WizardLanguage(StrEnum):
    ENGLISH = "en"
    FRENCH = "fr"


class NetworkMode(StrEnum):
    """How tablets reach the room. Certificates stay on unless home Wi-Fi is chosen."""

    ROOM_MTLS = "room_mtls"
    HOME_WIFI = "home_wifi"


class WizardStep(StrEnum):
    LANGUAGE = "language"
    NETWORK = "network"
    MANAGER = "manager"
    KIDS = "kids"
    READY = "ready"


class FirewallStatus(StrEnum):
    PRIVATE_READY = "private_ready"
    PUBLIC_NETWORK = "public_network"
    RULE_MISSING = "rule_missing"
    NOT_WINDOWS = "not_windows"
    UNKNOWN = "unknown"


class CertificateState(StrEnum):
    VALID = "valid"
    EXPIRED = "expired"
    MISSING = "missing"
    INVALID = "invalid"
    NOT_NEEDED = "not_needed"


STEPS = tuple(WizardStep)


@dataclass(frozen=True)
class SetupChoices:
    """What the adult saved on the wizard."""

    language: WizardLanguage = WizardLanguage.ENGLISH
    system_name: str = DEFAULT_NAME
    timezone: str = DEFAULT_TIMEZONE
    calm_sky: bool = True
    network_mode: NetworkMode = NetworkMode.ROOM_MTLS
    step: WizardStep = WizardStep.LANGUAGE
    finished: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "language", parse_language(self.language))
        object.__setattr__(self, "system_name", clean_system_name(self.system_name))
        object.__setattr__(self, "timezone", parse_timezone(self.timezone))
        object.__setattr__(self, "calm_sky", bool(self.calm_sky))
        object.__setattr__(self, "network_mode", parse_network_mode(self.network_mode))
        object.__setattr__(self, "step", parse_step(self.step))
        object.__setattr__(self, "finished", bool(self.finished))


@dataclass(frozen=True)
class NetworkFacts:
    lan_ipv4: str | None
    mdns_advertising: bool
    mdns_names: tuple[str, ...]
    tablet_port: int
    tablet_scheme: str


@dataclass(frozen=True)
class FirewallFacts:
    status: FirewallStatus
    guidance_key: str


@dataclass(frozen=True)
class CertificateFacts:
    status: CertificateState
    expires_at: str | None


@dataclass(frozen=True)
class LiveRoomFacts:
    unlocked: bool
    manager_linked: bool
    tablets_linked: int
    kid_tablets_live: int
    manager_tablets_live: int
    wall_connected: bool
    health_ok: bool
    certificates_required: bool


def parse_language(value: object) -> WizardLanguage:
    try:
        return WizardLanguage(str(value).strip().lower())
    except ValueError as error:
        raise ValidationError(message_key="setup_wizard_language") from error


def parse_network_mode(value: object) -> NetworkMode:
    try:
        return NetworkMode(str(value).strip().lower())
    except ValueError as error:
        raise ValidationError(message_key="setup_wizard_network_mode") from error


def parse_step(value: object) -> WizardStep:
    try:
        return WizardStep(str(value).strip().lower())
    except ValueError as error:
        raise ValidationError(message_key="setup_wizard_step") from error


def parse_timezone(value: object) -> str:
    zone = str(value or "").strip()
    if zone in ALLOWED_TIMEZONES:
        return zone
    raise ValidationError(message_key="setup_wizard_timezone")


def clean_system_name(value: object) -> str:
    name = " ".join(str(value or "").split())
    if not name:
        raise ValidationError(message_key="setup_wizard_system_name")
    if len(name) > MAX_NAME_LENGTH:
        raise ValidationError(message_key="setup_wizard_system_name")
    if any(ord(char) < 32 for char in name):
        raise ValidationError(message_key="setup_wizard_system_name")
    return name


def next_step(step: WizardStep) -> WizardStep:
    index = STEPS.index(step)
    if index >= len(STEPS) - 1:
        return WizardStep.READY
    return STEPS[index + 1]


def previous_step(step: WizardStep) -> WizardStep:
    index = STEPS.index(step)
    if index <= 0:
        return WizardStep.LANGUAGE
    return STEPS[index - 1]


def apply_choices(current: SetupChoices, incoming: SetupChoices) -> SetupChoices:
    """Keep a finished wizard finished unless the adult starts again."""
    finished = current.finished or incoming.finished or incoming.step is WizardStep.READY
    return replace(incoming, finished=finished)


def tablet_join_url(facts: NetworkFacts) -> str:
    host = facts.lan_ipv4 or (facts.mdns_names[0] if facts.mdns_names else "kids-galaxy.local")
    return f"{facts.tablet_scheme}://{host}:{facts.tablet_port}"


def hint_keys(
    choices: SetupChoices,
    network: NetworkFacts,
    firewall: FirewallFacts,
    certificates: CertificateFacts,
    live: LiveRoomFacts,
) -> tuple[str, ...]:
    """Stable keys the page turns into English or French sentences."""
    hints: list[str] = []
    if not network.lan_ipv4:
        hints.append("setupHintNoLan")
    if not network.mdns_advertising:
        hints.append("setupHintMdnsOff")
    if firewall.status is FirewallStatus.PUBLIC_NETWORK:
        hints.append("setupHintFirewallPublic")
    elif firewall.status is FirewallStatus.RULE_MISSING:
        hints.append("setupHintFirewallMissing")
    if live.certificates_required and certificates.status is CertificateState.EXPIRED:
        hints.append("setupHintCertExpired")
    elif live.certificates_required and certificates.status in {
        CertificateState.MISSING,
        CertificateState.INVALID,
    }:
        hints.append("setupHintCertMissing")
    if choices.network_mode is NetworkMode.HOME_WIFI and live.certificates_required:
        hints.append("setupHintHomeWifiKeptSecure")
    if choices.step in {WizardStep.MANAGER, WizardStep.KIDS} and not live.unlocked:
        hints.append("setupHintUnlock")
    if choices.step is WizardStep.KIDS and not live.manager_linked:
        hints.append("setupHintNeedManager")
    if choices.step is WizardStep.READY and not live.wall_connected:
        hints.append("setupHintOpenWall")
    return tuple(hints)
