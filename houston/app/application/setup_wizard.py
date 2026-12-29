"""Read and save the loopback setup wizard."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import asdict, replace

from app.application.behavior_use_cases import (
    GetGalaxyBehaviorUseCase,
    UpdateGalaxyBehaviorUseCase,
)
from app.domain.behavior import GalaxyBehaviorSettings, ProjectorLanguage
from app.domain.certificate_validity import CertificateValidity
from app.domain.setup_wizard import (
    CertificateFacts,
    CertificateState,
    LiveRoomFacts,
    SetupChoices,
    WizardLanguage,
    WizardStep,
    apply_choices,
    hint_keys,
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
        self._certificate_expiry = certificate_expiry
        self._room_language = room_language
        self._save_room_language = save_room_language
        self._platform = platform or ("windows" if os.name == "nt" else "linux")

    def status(self) -> dict:
        choices = self._choices_with_behavior()
        network = self._network.facts()
        firewall = self._firewall.facts()
        live = self._live_room()
        certificates = self._certificate_facts(live.certificates_required)
        payload = {
            **asdict(choices),
            "language": choices.language.value,
            "network_mode": choices.network_mode.value,
            "step": choices.step.value,
            "lan_ipv4": network.lan_ipv4,
            "mdns_advertising": network.mdns_advertising,
            "mdns_names": list(network.mdns_names),
            "tablet_url": tablet_join_url(network),
            "firewall_status": firewall.status.value,
            "firewall_guidance": firewall.guidance_key,
            "certificate_status": certificates.status.value,
            "certificate_expires_at": certificates.expires_at,
            "unlocked": live.unlocked,
            "manager_linked": live.manager_linked,
            "tablets_linked": live.tablets_linked,
            "kid_tablets_live": live.kid_tablets_live,
            "manager_tablets_live": live.manager_tablets_live,
            "wall_connected": live.wall_connected,
            "health_ok": live.health_ok,
            "certificates_required": live.certificates_required,
            "hints": list(hint_keys(choices, network, firewall, certificates, live)),
            "platform": self._platform,
        }
        return payload

    def save(self, incoming: SetupChoices) -> dict:
        saved = apply_choices(self._store.load(), incoming)
        self._store.save(saved)
        self._apply_behavior(saved)
        if self._save_room_language is not None:
            self._save_room_language(saved.language.value)
        return self.status()

    def _choices_with_behavior(self) -> SetupChoices:
        stored = self._store.load()
        behavior = self._get_behavior.execute().settings
        saved = self._room_language() if self._room_language is not None else None
        if saved == "fr":
            language = WizardLanguage.FRENCH
        elif saved == "en":
            language = WizardLanguage.ENGLISH
        else:
            language = (
                WizardLanguage.FRENCH
                if behavior.projector_language is ProjectorLanguage.FRENCH
                else WizardLanguage.ENGLISH
            )
        if stored.finished or stored.step is not WizardStep.LANGUAGE:
            language = stored.language
        return replace(
            stored,
            language=language if stored.step is WizardStep.LANGUAGE else stored.language,
            calm_sky=behavior.calm_mode if stored.step is WizardStep.LANGUAGE else stored.calm_sky,
        )

    def _apply_behavior(self, choices: SetupChoices) -> None:
        current = self._get_behavior.execute().settings
        language = (
            ProjectorLanguage.FRENCH
            if choices.language is WizardLanguage.FRENCH
            else ProjectorLanguage.ENGLISH
        )
        updated = GalaxyBehaviorSettings(
            mode=current.mode,
            manual_theme=current.manual_theme,
            region=current.region,
            planet_speed=current.planet_speed,
            ambient_effects=current.ambient_effects,
            projector_language=language,
            asteroid_belt_enabled=current.asteroid_belt_enabled,
            comets_enabled=current.comets_enabled,
            comet_frequency=current.comet_frequency,
            flyby_asteroids_enabled=current.flyby_asteroids_enabled,
            flyby_frequency=current.flyby_frequency,
            planet_rendering=current.planet_rendering,
            calm_mode=choices.calm_sky,
            clean_wall=current.clean_wall,
            planet_visits=current.planet_visits,
            newest_name_seconds=current.newest_name_seconds,
            enabled_themes=current.enabled_themes,
        )
        self._update_behavior.execute(updated)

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
    tablets_linked = int(enrollment.linked_tablet_count()) if enrollment else 0
    kid_live = int(snapshot.kid_tablets) if snapshot else 0
    manager_live = int(snapshot.manager_tablets) if snapshot else 0
    wall = bool(snapshot.wall_connected) if snapshot else False
    return LiveRoomFacts(
        unlocked=unlocked,
        manager_linked=manager_linked,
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
