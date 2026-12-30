"""Read and save the loopback setup wizard."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import asdict, replace

from app.application.behavior_use_cases import (
    GetGalaxyBehaviorUseCase,
    UpdateGalaxyBehaviorUseCase,
)
from app.application.room_identity import RoomIdentity
from app.domain.behavior import GalaxyBehaviorSettings, ProjectorLanguage
from app.domain.certificate_validity import CertificateValidity
from app.domain.holidays import CanadianRegion
from app.domain.setup_wizard import (
    ALLOWED_TIMEZONES,
    DEFAULT_TIMEZONE,
    REGION_OF_TIMEZONE,
    CertificateFacts,
    CertificateState,
    LiveRoomFacts,
    SetupChoices,
    WizardLanguage,
    apply_choices,
    network_problems,
    tablet_join_url,
)
from app.ports import (
    CertificateInspector,
    FirewallProbe,
    NetworkProbe,
    SetupWizardStore,
)


def _certificate_state(status: CertificateValidity | str) -> CertificateState:
    value = str(status)
    mapping = {
        CertificateValidity.VALID.value: CertificateState.VALID,
        CertificateValidity.EXPIRED.value: CertificateState.EXPIRED,
        CertificateValidity.MISSING.value: CertificateState.MISSING,
        CertificateValidity.NOT_YET_VALID.value: CertificateState.INVALID,
        CertificateValidity.INVALID.value: CertificateState.INVALID,
    }
    return mapping.get(value, CertificateState.INVALID)


class SetupWizard:
    """The first-run wizard of the room computer."""

    def __init__(
        self,
        store: SetupWizardStore,
        network: NetworkProbe,
        firewall: FirewallProbe,
        certificates: CertificateInspector | None,
        get_behavior: GetGalaxyBehaviorUseCase,
        update_behavior: UpdateGalaxyBehaviorUseCase,
        live_room,
        *,
        identity: RoomIdentity,
        first_timezone: str | None = None,
        certificate_expiry=None,
        room_language: Callable[[], str | None] | None = None,
        save_room_language: Callable[[str], None] | None = None,
        platform: str | None = None,
    ):
        self._store = store
        self._network = network
        self._firewall = firewall
        self._certificates = certificates
        self._get_behavior = get_behavior
        self._update_behavior = update_behavior
        self._live_room = live_room
        self._identity = identity
        self._first_timezone = first_timezone or DEFAULT_TIMEZONE
        self._certificate_expiry = certificate_expiry
        self._room_language = room_language
        self._save_room_language = save_room_language
        self._platform = platform or ("windows" if os.name == "nt" else "linux")

    def status(self) -> dict:
        choices = self._choices()
        network = self._network.facts()
        firewall = self._firewall.facts()
        live = self._live_room()
        certificates = self._certificate_facts(live.certificates_required)
        payload = {
            **asdict(choices),
            "language": choices.language.value,
            "network_mode": choices.network_mode.value,
            "step": choices.step.value,
            "timezones": list(ALLOWED_TIMEZONES),
            "region": choices.region.value,
            "region_of_timezone": {
                zone: region.value for zone, region in REGION_OF_TIMEZONE.items()
            },
            "lan_ipv4": network.lan_ipv4,
            "mdns_advertising": network.mdns_advertising,
            "mdns_names": list(network.mdns_names),
            "tablet_url": tablet_join_url(network),
            "firewall_status": firewall.status.value,
            "certificate_status": certificates.status.value,
            "certificate_expires_at": certificates.expires_at,
            "unlocked": live.unlocked,
            "manager_linked": live.manager_linked,
            "kid_linked": live.kid_linked,
            "tablets_linked": live.tablets_linked,
            "kid_tablets_live": live.kid_tablets_live,
            "manager_tablets_live": live.manager_tablets_live,
            "wall_connected": live.wall_connected,
            "health_ok": live.health_ok,
            "certificates_required": live.certificates_required,
            "problems": [
                problem.value for problem in network_problems(network, firewall, certificates)
            ],
            "platform": self._platform,
        }
        return payload

    def save(self, incoming: SetupChoices) -> dict:
        before = self._store.load()
        saved = apply_choices(before, incoming)
        self._store.save(saved)
        self._apply_to_the_wall(before, saved)
        if self._save_room_language is not None:
            self._save_room_language(saved.language.value)
        return self.status()

    def _choices(self) -> SetupChoices:
        """The saved answers. What the wall has too is shown as it is there now."""
        wall = self._get_behavior.execute().settings
        saved = self._store.load()
        choices = saved or SetupChoices(
            language=self._first_language(wall),
            timezone=self._first_timezone,
        )
        return replace(
            choices,
            system_name=self._identity.galaxy().name,
            region=wall.region if saved else self._first_region(wall),
            calm_sky=wall.calm_mode,
        )

    def _first_region(self, wall: GalaxyBehaviorSettings) -> CanadianRegion:
        """The time zone proposes a province, unless a manager has already chosen one."""
        if wall.region is not GalaxyBehaviorSettings().region:
            return wall.region
        return REGION_OF_TIMEZONE.get(self._first_timezone, wall.region)

    def _first_language(self, wall: GalaxyBehaviorSettings) -> WizardLanguage:
        """The language of the installer. A room without an installer has the wall's."""
        installed = self._room_language() if self._room_language is not None else None
        if installed in tuple(WizardLanguage):
            return WizardLanguage(installed)
        return WizardLanguage(wall.projector_language.value)

    def _apply_to_the_wall(self, before: SetupChoices | None, saved: SetupChoices) -> None:
        """Change what was changed on this page. A manager tablet can have set the rest since."""
        wall = self._get_behavior.execute().settings
        wanted = replace(wall, calm_mode=saved.calm_sky, region=saved.region)
        if before is None or before.language is not saved.language:
            wanted = replace(wanted, projector_language=ProjectorLanguage(saved.language.value))
        if wanted != wall:
            self._update_behavior.execute(wanted)

    def _certificate_facts(self, required: bool) -> CertificateFacts:
        if not required:
            return CertificateFacts(CertificateState.NOT_NEEDED, None)
        if self._certificates is None:
            return CertificateFacts(CertificateState.MISSING, None)
        status = _certificate_state(self._certificates.room_certificate_status())
        expires = None
        if self._certificate_expiry is not None:
            expires = self._certificate_expiry()
        return CertificateFacts(status, expires)


def live_room_facts(
    *,
    enrollment,
    health,
    certificates_required: bool,
) -> LiveRoomFacts:
    snapshot = health.execute() if health is not None else None
    unlocked = bool(enrollment and enrollment.setup_is_unlocked())
    manager_linked = bool(enrollment and enrollment.manager_already_linked())
    kid_linked = bool(enrollment and enrollment.kid_already_linked())
    tablets_linked = int(enrollment.linked_tablet_count()) if enrollment else 0
    kid_live = int(snapshot.kid_tablets) if snapshot else 0
    manager_live = int(snapshot.manager_tablets) if snapshot else 0
    wall = bool(snapshot.wall_connected) if snapshot else False
    return LiveRoomFacts(
        unlocked=unlocked,
        manager_linked=manager_linked,
        kid_linked=kid_linked,
        tablets_linked=tablets_linked,
        kid_tablets_live=kid_live,
        manager_tablets_live=manager_live,
        wall_connected=wall,
        health_ok=True,
        certificates_required=certificates_required,
    )


# Imported by tests that build choices without going through HTTP.
__all__ = [
    "SetupWizard",
    "live_room_facts",
]
