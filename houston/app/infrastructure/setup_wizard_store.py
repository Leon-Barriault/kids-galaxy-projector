"""Persist the setup wizard choices next to the other room state."""

from __future__ import annotations

import json
from pathlib import Path

from app.domain.errors import DomainError
from app.domain.setup_wizard import (
    DEFAULT_TIMEZONE,
    NetworkMode,
    SetupChoices,
    WizardLanguage,
    WizardStep,
)
from app.infrastructure.private_json import write_private_json
from app.ports import SetupWizardStore

FILE_NAME = "setup-wizard.json"


class JsonSetupWizardStore(SetupWizardStore):
    def __init__(self, state_dir: Path):
        self._path = Path(state_dir) / FILE_NAME

    def load(self) -> SetupChoices:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return SetupChoices()
        except (OSError, ValueError, TypeError):
            return SetupChoices()
        if not isinstance(raw, dict):
            return SetupChoices()
        try:
            return SetupChoices(
                language=raw.get("language", WizardLanguage.ENGLISH),
                system_name=raw.get("system_name", SetupChoices().system_name),
                timezone=raw.get("timezone", DEFAULT_TIMEZONE),
                calm_sky=bool(raw.get("calm_sky", True)),
                network_mode=raw.get("network_mode", NetworkMode.ROOM_MTLS),
                step=raw.get("step", WizardStep.LANGUAGE),
                finished=bool(raw.get("finished", False)),
            )
        except (TypeError, ValueError, DomainError):
            return SetupChoices()

    def save(self, choices: SetupChoices) -> None:
        payload = {
            "language": choices.language.value,
            "system_name": choices.system_name,
            "timezone": choices.timezone,
            "calm_sky": choices.calm_sky,
            "network_mode": choices.network_mode.value,
            "step": choices.step.value,
            "finished": choices.finished,
        }
        write_private_json(self._path, payload)
