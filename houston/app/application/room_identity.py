"""The name and the time zone of the room, as an adult chose them on the setup page."""

from __future__ import annotations

from app.domain.galaxy import DEFAULT_NAME, Galaxy
from app.ports import SetupWizardStore


class RoomIdentity:
    """Read each time it is needed: the page can change both while the room is open."""

    def __init__(self, store: SetupWizardStore, installed: Galaxy):
        self._store = store
        self._installed = installed

    def galaxy(self) -> Galaxy:
        """The typed name. Until somebody types one, the name given at installation."""
        saved = self._store.load()
        if saved is None or saved.system_name == DEFAULT_NAME:
            return self._installed
        return Galaxy(name=saved.system_name)

    def timezone(self) -> str | None:
        """The chosen time zone, or None: then the clock of the computer decides."""
        saved = self._store.load()
        return None if saved is None else saved.timezone
