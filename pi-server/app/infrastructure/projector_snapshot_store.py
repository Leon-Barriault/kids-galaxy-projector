"""Persist and reload projector WebGL hero snapshots."""

from __future__ import annotations

import io
import logging
import shutil
from pathlib import Path

from PIL import Image

from app.domain.errors import ValidationError
from app.domain.planet import Planet

logger = logging.getLogger(__name__)


class ProjectorSnapshotStore:
    SNAPSHOT_SIZE = 700
    MAX_SNAPSHOT_BYTES = 5 * 1024 * 1024

    def __init__(self, snapshot_dir: Path) -> None:
        self.snapshot_dir = snapshot_dir
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, planet: Planet) -> Path:
        return self.snapshot_dir / f"{planet.id}.png"

    def has_snapshot(self, planet: Planet) -> bool:
        return self.path_for(planet).is_file()

    def store(self, planet: Planet, png_bytes: bytes) -> None:
        if not png_bytes or len(png_bytes) > self.MAX_SNAPSHOT_BYTES:
            raise ValidationError(message_key="snapshot_empty_or_large")
        if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValidationError(message_key="snapshot_not_png")

        try:
            with Image.open(io.BytesIO(png_bytes)) as image:
                image.verify()
            with Image.open(io.BytesIO(png_bytes)) as image:
                if image.size != (self.SNAPSHOT_SIZE, self.SNAPSHOT_SIZE):
                    raise ValidationError(
                        message_key="snapshot_wrong_size",
                        width=self.SNAPSHOT_SIZE,
                        height=self.SNAPSHOT_SIZE,
                    )
        except ValidationError:
            raise
        except (OSError, SyntaxError) as error:
            raise ValidationError(message_key="snapshot_invalid_png") from error

        target = self.path_for(planet)
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(png_bytes)
        temporary.replace(target)

    def discard(self, planet_id: str) -> None:
        """Forget the picture of a planet that left the store."""
        try:
            (self.snapshot_dir / f"{planet_id}.png").unlink(missing_ok=True)
        except OSError as error:
            logger.warning("Could not remove the picture of %s: %s", planet_id, error)

    def keep_only(self, planet_ids: set[str]) -> None:
        """
        Forget every picture without a planet, and the folders of older versions.

        They are children's drawings. "Clear all" did not remove them before.
        """
        for path in self.snapshot_dir.glob("*.png"):
            if path.stem not in planet_ids:
                self.discard(path.stem)
        generation = self.snapshot_dir.name.rsplit("-v", 1)[0]
        for folder in self.snapshot_dir.parent.glob(f"{generation}*"):
            if folder.is_dir() and folder != self.snapshot_dir:
                shutil.rmtree(folder, ignore_errors=True)

    def read_png(self, planet: Planet) -> bytes | None:
        path = self.path_for(planet)
        if not path.is_file():
            return None
        return path.read_bytes()

    def load_image(self, planet: Planet) -> Image.Image | None:
        path = self.path_for(planet)
        if not path.is_file():
            return None
        try:
            with Image.open(path) as image:
                return image.convert("RGBA")
        except OSError:
            path.unlink(missing_ok=True)
            return None
