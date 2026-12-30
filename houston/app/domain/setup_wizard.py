"""Rules for the loopback first-run wizard.

The wizard records the language, the room name, the time zone, the province, Calm sky,
and which Wi-Fi the room uses. Every tablet has its own card on either Wi-Fi: nothing here
turns certificate checks off.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from app.domain.errors import ValidationError
from app.domain.galaxy import DEFAULT_NAME, MAX_NAME_LENGTH
from app.domain.holidays import CanadianRegion

DEFAULT_TIMEZONE = "America/Toronto"
ALLOWED_TIMEZONES = (
    "America/St_Johns",
    "America/Halifax",
    "America/Toronto",
    "America/Winnipeg",
    "America/Regina",
    "America/Edmonton",
    "America/Vancouver",
    "America/Whitehorse",
    "UTC",
)
#: A first answer to "Which province?". The person can choose another one.
REGION_OF_TIMEZONE = {
    "America/St_Johns": CanadianRegion.OTHER_CANADA,
    "America/Halifax": CanadianRegion.NEW_BRUNSWICK,
    "America/Toronto": CanadianRegion.QUEBEC,
    "America/Winnipeg": CanadianRegion.OTHER_CANADA,
    "America/Regina": CanadianRegion.SASKATCHEWAN,
    "America/Edmonton": CanadianRegion.ALBERTA,
    "America/Vancouver": CanadianRegion.BRITISH_COLUMBIA,
    "America/Whitehorse": CanadianRegion.OTHER_CANADA,
    "UTC": CanadianRegion.OTHER_CANADA,
}


class WizardLanguage(StrEnum):
    ENGLISH = "en"
    FRENCH = "fr"


class NetworkMode(StrEnum):
    """Which Wi-Fi the tablets and this computer share. Both keep the tablet cards."""

    #: The travel router or the hotspot of the room.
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


class NetworkProblem(StrEnum):
    """Why a tablet cannot join yet. The page explains each one in the two languages."""

    NO_NETWORK = "no_network"
    NOT_ANNOUNCED = "not_announced"
    PUBLIC_NETWORK = "public_network"
    FIREWALL_RULE_MISSING = "firewall_rule_missing"
    CARDS_EXPIRED = "cards_expired"
    CARDS_MISSING = "cards_missing"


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
    region: CanadianRegion = REGION_OF_TIMEZONE[DEFAULT_TIMEZONE]
    calm_sky: bool = True
    network_mode: NetworkMode = NetworkMode.ROOM_MTLS
    step: WizardStep = WizardStep.LANGUAGE
    finished: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "language", parse_language(self.language))
        object.__setattr__(self, "system_name", clean_system_name(self.system_name))
        object.__setattr__(self, "timezone", parse_timezone(self.timezone))
        object.__setattr__(self, "region", parse_region(self.region))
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


@dataclass(frozen=True)
class CertificateFacts:
    status: CertificateState
    expires_at: str | None


@dataclass(frozen=True)
class LiveRoomFacts:
    unlocked: bool
    manager_linked: bool
    kid_linked: bool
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


def parse_region(value: object) -> CanadianRegion:
    try:
        return CanadianRegion(str(value).strip().lower())
    except ValueError as error:
        raise ValidationError(message_key="setup_wizard_region") from error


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


def apply_choices(current: SetupChoices | None, incoming: SetupChoices) -> SetupChoices:
    """A room that was ready once stays ready while somebody looks at an earlier step."""
    was_finished = current is not None and current.finished
    finished = was_finished or incoming.finished or incoming.step is WizardStep.READY
    return replace(incoming, finished=finished)


def tablet_join_url(facts: NetworkFacts) -> str:
    host = facts.lan_ipv4 or (facts.mdns_names[0] if facts.mdns_names else "kids-galaxy.local")
    return f"{facts.tablet_scheme}://{host}:{facts.tablet_port}"


def network_problems(
    network: NetworkFacts,
    firewall: FirewallFacts,
    certificates: CertificateFacts,
) -> tuple[NetworkProblem, ...]:
    """Everything on this computer that keeps a tablet out, the first thing to repair first."""
    problems: list[NetworkProblem] = []
    if not network.lan_ipv4:
        problems.append(NetworkProblem.NO_NETWORK)
    elif not network.mdns_advertising:
        problems.append(NetworkProblem.NOT_ANNOUNCED)
    if firewall.status is FirewallStatus.PUBLIC_NETWORK:
        problems.append(NetworkProblem.PUBLIC_NETWORK)
    elif firewall.status is FirewallStatus.RULE_MISSING:
        problems.append(NetworkProblem.FIREWALL_RULE_MISSING)
    if certificates.status is CertificateState.EXPIRED:
        problems.append(NetworkProblem.CARDS_EXPIRED)
    elif certificates.status in {CertificateState.MISSING, CertificateState.INVALID}:
        problems.append(NetworkProblem.CARDS_MISSING)
    return tuple(problems)
