"""The folder of this computer that holds the two app files."""

import logging
import threading
from pathlib import Path

from app.domain.app_sharing import AppFile
from app.infrastructure.app_file_reader import NotAnAppError, read_app_file
from app.ports import AppShelf

logger = logging.getLogger(__name__)


class FolderAppShelf(AppShelf):
    """Looks each time, because an adult may add a file at any moment. Reads a file once."""

    def __init__(self, folder: Path):
        self._folder = Path(folder)
        self._known: dict[tuple[Path, float, int], AppFile | None] = {}
        self._lock = threading.Lock()

    def files(self) -> tuple[AppFile, ...]:
        with self._lock:
            seen = {}
            for path in self._app_paths():
                try:
                    facts = path.stat()
                except OSError:
                    continue  # Removed a moment ago.
                mark = (path, facts.st_mtime, facts.st_size)
                seen[mark] = self._known[mark] if mark in self._known else _read(path)
            self._known = seen
            return tuple(app for app in seen.values() if app is not None)

    def _app_paths(self) -> list[Path]:
        try:
            return sorted(
                path
                for path in self._folder.iterdir()
                if path.suffix.lower() == ".apk" and path.is_file() and not path.is_symlink()
            )
        except OSError:
            return []


def _read(path: Path) -> AppFile | None:
    try:
        return read_app_file(path)
    except NotAnAppError:
        logger.warning("%s is not a complete Android app file", path.name)
        return None
