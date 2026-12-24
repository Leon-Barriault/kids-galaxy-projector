"""Persist and reload projector WebGL hero snapshots."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from app.domain.errors import ValidationError
from app.domain.planet import Planet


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
