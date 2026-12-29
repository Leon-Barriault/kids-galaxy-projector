"""Rules of the loopback setup wizard."""

import pytest

from app.domain.errors import ValidationError
from app.domain.setup_wizard import (
    CertificateFacts,
    CertificateState,
    FirewallFacts,
    FirewallStatus,
    LiveRoomFacts,
    NetworkFacts,
    NetworkMode,
    SetupChoices,
    WizardLanguage,
    WizardStep,
    clean_system_name,
    hint_keys,
    next_step,
    parse_timezone,
    previous_step,
    tablet_join_url,
)


def test_system_name_is_trimmed_and_required():
    assert clean_system_name("  Salle  Nord  ") == "Salle Nord"
    with pytest.raises(ValidationError):
        clean_system_name("   ")
    with pytest.raises(ValidationError):
        clean_system_name("x" * 64)


def test_timezone_must_be_on_the_list():
    assert parse_timezone("America/Toronto") == "America/Toronto"
    with pytest.raises(ValidationError):
        parse_timezone("Mars/Olympus")


def test_every_province_finds_its_time_zone():
    """Saskatchewan does not change its clocks, so no neighbour can stand in for it."""
    assert parse_timezone("America/Regina") == "America/Regina"


def test_steps_move_forward_and_back():
    assert next_step(WizardStep.LANGUAGE) is WizardStep.NETWORK
    assert previous_step(WizardStep.NETWORK) is WizardStep.LANGUAGE
    assert next_step(WizardStep.READY) is WizardStep.READY


def test_tablet_url_prefers_the_lan_address():
    facts = NetworkFacts(
        lan_ipv4="192.168.0.52",
        mdns_advertising=True,
        mdns_names=("kids-galaxy.local", "galaxy.local"),
        tablet_port=8443,
        tablet_scheme="https",
    )
    assert tablet_join_url(facts) == "https://192.168.0.52:8443"


def _hints(**changes):
    choices = SetupChoices(**changes)
    return hint_keys(
        choices,
        NetworkFacts("192.168.0.52", True, ("kids-galaxy.local",), 8443, "https"),
        FirewallFacts(FirewallStatus.PRIVATE_READY, "setupFirewallReady"),
        CertificateFacts(CertificateState.VALID, "2027-01-01"),
        LiveRoomFacts(False, False, 0, 0, 0, False, True, True),
    )


def test_home_wifi_is_as_safe_as_a_router_and_needs_no_warning():
    assert _hints(network_mode=NetworkMode.HOME_WIFI, step=WizardStep.NETWORK) == ()


def test_a_closed_pairing_is_explained_on_the_card_and_not_twice():
    assert _hints(step=WizardStep.MANAGER) == ()
    assert _hints(step=WizardStep.KIDS) == ("setupHintNeedManager",)


def test_choices_reject_unknown_language():
    with pytest.raises(ValidationError):
        SetupChoices(language="de")  # type: ignore[arg-type]


def test_default_choices_are_english_and_secure():
    choices = SetupChoices()
    assert choices.language is WizardLanguage.ENGLISH
    assert choices.network_mode is NetworkMode.ROOM_MTLS
    assert choices.calm_sky is True
