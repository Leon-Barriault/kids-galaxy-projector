"""Persist the setup wizard choices next to the other room state."""

from __future__ import annotations

import json
from pathlib import Path

from app.domain.errors import DomainError
from app.domain.galaxy import DEFAULT_NAME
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

    def load(self) -> SetupChoices | None:
        """The saved answers. A file that is missing or damaged counts as none."""
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(raw, dict):
            return None
        try:
            return SetupChoices(
                language=raw.get("language", WizardLanguage.ENGLISH),
                system_name=raw.get("system_name", DEFAULT_NAME),
                timezone=raw.get("timezone", DEFAULT_TIMEZONE),
                calm_sky=bool(raw.get("calm_sky", True)),
                network_mode=raw.get("network_mode", NetworkMode.ROOM_MTLS),
                step=raw.get("step", WizardStep.LANGUAGE),
                finished=bool(raw.get("finished", False)),
            )
        except (TypeError, ValueError, DomainError):
            return None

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
