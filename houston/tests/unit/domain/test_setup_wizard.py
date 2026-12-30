"""Rules of the loopback setup wizard."""

import pytest

from app.domain.errors import ValidationError
from app.domain.holidays import CanadianRegion
from app.domain.setup_wizard import (
    ALLOWED_TIMEZONES,
    REGION_OF_TIMEZONE,
    CertificateFacts,
    CertificateState,
    FirewallFacts,
    FirewallStatus,
    NetworkFacts,
    NetworkMode,
    NetworkProblem,
    SetupChoices,
    WizardLanguage,
    WizardStep,
    clean_system_name,
    network_problems,
    next_step,
    parse_region,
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


def test_every_time_zone_proposes_a_province():
    assert set(REGION_OF_TIMEZONE) == set(ALLOWED_TIMEZONES)
    assert REGION_OF_TIMEZONE["America/Vancouver"] is CanadianRegion.BRITISH_COLUMBIA
    assert REGION_OF_TIMEZONE["America/Toronto"] is CanadianRegion.QUEBEC


def test_the_province_must_be_on_the_list():
    assert parse_region("ca-on") is CanadianRegion.ONTARIO
    with pytest.raises(ValidationError):
        parse_region("mars")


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


def _problems(
    *,
    address="192.168.0.52",
    announced=True,
    firewall=FirewallStatus.PRIVATE_READY,
    cards=CertificateState.VALID,
):
    return network_problems(
        NetworkFacts(address, announced, ("kids-galaxy.local",), 8443, "https"),
        FirewallFacts(firewall),
        CertificateFacts(cards, "2027-01-01"),
    )


def test_a_room_that_is_in_order_has_nothing_to_report():
    assert _problems() == ()
    assert _problems(firewall=FirewallStatus.NOT_WINDOWS) == ()
    assert _problems(cards=CertificateState.NOT_NEEDED) == ()


@pytest.mark.parametrize(
    ("facts", "problem"),
    [
        ({"address": None, "announced": False}, NetworkProblem.NO_NETWORK),
        ({"announced": False}, NetworkProblem.NOT_ANNOUNCED),
        ({"firewall": FirewallStatus.PUBLIC_NETWORK}, NetworkProblem.PUBLIC_NETWORK),
        ({"firewall": FirewallStatus.RULE_MISSING}, NetworkProblem.FIREWALL_RULE_MISSING),
        ({"cards": CertificateState.EXPIRED}, NetworkProblem.CARDS_EXPIRED),
        ({"cards": CertificateState.INVALID}, NetworkProblem.CARDS_MISSING),
    ],
)
def test_one_cause_is_reported_once(facts, problem):
    assert _problems(**facts) == (problem,)


def test_choices_reject_unknown_language():
    with pytest.raises(ValidationError):
        SetupChoices(language="de")  # type: ignore[arg-type]


def test_default_choices_are_english_and_secure():
    choices = SetupChoices()
    assert choices.language is WizardLanguage.ENGLISH
    assert choices.network_mode is NetworkMode.ROOM_MTLS
    assert choices.calm_sky is True
