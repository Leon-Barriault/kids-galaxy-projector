"""Persist the setup wizard choices next to the other room state."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from app.domain.errors import DomainError
from app.domain.setup_wizard import (
    DEFAULT_TIMEZONE,
    NetworkMode,
    SetupChoices,
    WizardLanguage,
    WizardStep,
)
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
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "language": choices.language.value,
            "system_name": choices.system_name,
            "timezone": choices.timezone,
            "calm_sky": choices.calm_sky,
            "network_mode": choices.network_mode.value,
            "step": choices.step.value,
            "finished": choices.finished,
        }
        handle, temporary = tempfile.mkstemp(prefix=f"{FILE_NAME}.", dir=self._path.parent)
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                json.dump(payload, file)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self._path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
