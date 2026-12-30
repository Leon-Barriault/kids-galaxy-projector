"""The wizard use case saves choices and reports live room facts."""

from dataclasses import replace

from app.application.room_identity import RoomIdentity
from app.application.setup_wizard import SetupWizard, live_room_facts
from app.domain.behavior import GalaxyBehaviorSettings, ProjectorLanguage
from app.domain.certificate_validity import CertificateValidity
from app.domain.galaxy import Galaxy
from app.domain.holidays import CanadianRegion
from app.domain.setup_wizard import (
    FirewallFacts,
    FirewallStatus,
    NetworkFacts,
    SetupChoices,
    WizardLanguage,
    WizardStep,
)


class MemoryStore:
    def __init__(self):
        self.choices = None

    def load(self):
        return self.choices

    def save(self, choices):
        self.choices = choices


class FixedNetwork:
    def facts(self):
        return NetworkFacts("192.168.1.20", True, ("kids-galaxy.local",), 8443, "https")


class FixedFirewall:
    def facts(self):
        return FirewallFacts(FirewallStatus.NOT_WINDOWS)


class FixedCertificates:
    def room_certificate_status(self):
        return CertificateValidity.VALID


class BehaviorRepo:
    def __init__(self):
        self.settings = GalaxyBehaviorSettings.for_new_room()

    def load(self):
        return self.settings

    def save(self, settings):
        self.settings = settings


class Clock:
    def today(self):
        from datetime import date

        return date(2026, 12, 28)


class Publisher:
    def publish(self, event):
        self.event = event


def _wizard(installed_name="Kids Galaxy", timezone="America/Toronto"):
    from app.application.behavior_use_cases import (
        GetGalaxyBehaviorUseCase,
        UpdateGalaxyBehaviorUseCase,
    )
    from app.domain.behavior import SeasonalThemeResolver

    repo = BehaviorRepo()
    clock = Clock()
    resolver = SeasonalThemeResolver()
    store = MemoryStore()
    wizard = SetupWizard(
        store,
        FixedNetwork(),
        FixedFirewall(),
        FixedCertificates(),
        GetGalaxyBehaviorUseCase(repo, clock, resolver),
        UpdateGalaxyBehaviorUseCase(repo, Publisher(), clock, resolver),
        lambda: live_room_facts(enrollment=None, health=None, certificates_required=True),
        identity=RoomIdentity(store, Galaxy(name=installed_name)),
        first_timezone=timezone,
        certificate_expiry=lambda: "2027-06-01",
    )
    return wizard, store, repo


def test_status_includes_lan_and_tablet_url():
    wizard, _, _ = _wizard()
    status = wizard.status()
    assert status["lan_ipv4"] == "192.168.1.20"
    assert status["tablet_url"] == "https://192.168.1.20:8443"
    assert status["certificate_expires_at"] == "2027-06-01"
    assert status["firewall_status"] == "not_windows"
    assert status["problems"] == []


def test_first_step_uses_the_installer_language():
    wizard, _, _ = _wizard()
    wizard._room_language = lambda: "fr"
    assert wizard.status()["language"] == "fr"
    assert wizard.status()["platform"] in {"linux", "windows"}


def test_save_writes_language_and_calm_sky():
    wizard, store, repo = _wizard()
    wizard.save(
        SetupChoices(
            language=WizardLanguage.FRENCH,
            system_name="Salle Nord",
            timezone="America/Toronto",
            calm_sky=False,
            step=WizardStep.NETWORK,
        )
    )
    assert store.load().system_name == "Salle Nord"
    assert repo.settings.projector_language is ProjectorLanguage.FRENCH
    assert repo.settings.calm_mode is False


def test_a_new_room_suggests_what_this_computer_already_knows():
    wizard, _, _ = _wizard(installed_name="Salle des Lucioles", timezone="America/Vancouver")
    status = wizard.status()
    assert status["system_name"] == "Salle des Lucioles"
    assert status["timezone"] == "America/Vancouver"
    assert "America/Regina" in status["timezones"]


def test_a_new_room_proposes_the_province_of_its_time_zone():
    wizard, _, _ = _wizard(timezone="America/Vancouver")
    status = wizard.status()
    assert status["region"] == "ca-bc"
    assert status["region_of_timezone"]["America/Edmonton"] == "ca-ab"


def test_the_province_that_the_manager_chose_wins_over_the_time_zone():
    wizard, _, repo = _wizard(timezone="America/Vancouver")
    repo.settings = replace(repo.settings, region=CanadianRegion.ONTARIO)
    assert wizard.status()["region"] == "ca-on"


def test_the_answer_decides_which_holidays_come():
    wizard, store, repo = _wizard(timezone="America/Vancouver")
    wizard.save(SetupChoices(region=CanadianRegion.ALBERTA, step=WizardStep.NETWORK))
    assert repo.settings.region is CanadianRegion.ALBERTA

    # The manager changes it later on the Sky tab, and the wizard shows it so.
    repo.settings = replace(repo.settings, region=CanadianRegion.QUEBEC)
    assert store.load() is not None
    assert wizard.status()["region"] == "ca-qc"


def test_a_later_visit_leaves_the_wall_as_the_manager_tablet_set_it():
    """Somebody opens the page again to link one more tablet, and only presses Back."""
    wizard, store, repo = _wizard()
    wizard.save(SetupChoices(step=WizardStep.READY, finished=True, calm_sky=True))
    repo.settings = replace(
        repo.settings, calm_mode=False, projector_language=ProjectorLanguage.FRENCH
    )

    page = wizard.status()
    assert page["calm_sky"] is False
    wizard.save(replace(store.load(), step=WizardStep.KIDS, calm_sky=page["calm_sky"]))

    assert repo.settings.calm_mode is False
    assert repo.settings.projector_language is ProjectorLanguage.FRENCH


def test_saving_keeps_the_settings_that_are_not_on_this_page():
    wizard, _, repo = _wizard()
    repo.settings = replace(repo.settings, newest_name_seconds=5, comets_enabled=True)
    wizard.save(SetupChoices(calm_sky=False))
    assert repo.settings.calm_mode is False
    assert repo.settings.newest_name_seconds == 5
    assert repo.settings.comets_enabled is True


def test_the_first_save_gives_the_wall_the_language_of_the_page():
    wizard, _, repo = _wizard()
    wizard._room_language = lambda: "fr"
    page = wizard.status()
    wizard.save(SetupChoices(language=page["language"], step=WizardStep.NETWORK))
    assert repo.settings.projector_language is ProjectorLanguage.FRENCH
