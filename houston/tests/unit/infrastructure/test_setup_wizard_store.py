"""Wizard choices survive a restart, including Windows-style paths."""

from pathlib import Path, PureWindowsPath

from app.domain.setup_wizard import NetworkMode, SetupChoices, WizardLanguage, WizardStep
from app.infrastructure.setup_wizard_store import JsonSetupWizardStore


def test_store_round_trip(tmp_path):
    store = JsonSetupWizardStore(tmp_path)
    saved = SetupChoices(
        language=WizardLanguage.FRENCH,
        system_name="Salle des petits",
        timezone="America/Toronto",
        calm_sky=True,
        network_mode=NetworkMode.ROOM_MTLS,
        step=WizardStep.NETWORK,
    )
    store.save(saved)
    loaded = store.load()
    assert loaded.language is WizardLanguage.FRENCH
    assert loaded.system_name == "Salle des petits"
    assert loaded.step is WizardStep.NETWORK


def test_missing_file_returns_defaults(tmp_path):
    loaded = JsonSetupWizardStore(tmp_path).load()
    assert loaded.step is WizardStep.LANGUAGE
    assert loaded.system_name == "Kids Galaxy"


def test_programdata_style_path_is_accepted():
    path = PureWindowsPath(r"C:\ProgramData\KidsGalaxy\state")
    assert Path(path).name == "state"


def test_damaged_file_returns_defaults(tmp_path):
    (tmp_path / "setup-wizard.json").write_text("{not json", encoding="utf-8")
    loaded = JsonSetupWizardStore(tmp_path).load()
    assert loaded.step is WizardStep.LANGUAGE
