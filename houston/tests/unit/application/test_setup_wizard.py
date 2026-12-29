"""The wizard use case saves choices and reports live room facts."""

from app.application.setup_wizard import SetupWizard, live_room_facts
from app.domain.behavior import GalaxyBehaviorSettings, ProjectorLanguage
from app.domain.certificate_validity import CertificateValidity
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
        self.choices = SetupChoices()

    def load(self):
        return self.choices

    def save(self, choices):
        self.choices = choices


class FixedNetwork:
    def facts(self):
        return NetworkFacts("192.168.1.20", True, ("kids-galaxy.local",), 8443, "https")


class FixedFirewall:
    def facts(self):
        return FirewallFacts(FirewallStatus.NOT_WINDOWS, "setupFirewallLinux")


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


def _wizard():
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
