"""
Filesystem-backed planet repository.

Layout: `<id>_<safe name>.png` alongside `<id>_<safe name>.json`. New kid-tablet
uploads also include `<id>_<safe name>.drawing.json`, a vector sidecar that
preserves background colour and authored brush paths without changing the
backward-compatible metadata file used by older planets.
"""

import contextlib
import functools
import json
import logging
import os
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from app.domain.image_rules import PNG_MAGIC
from app.domain.naming import build_stored_filename
from app.domain.orbit import GALLERY_LANE_COUNT, assign_orbit_slot, occupied_slots
from app.domain.planet import Planet
from app.domain.planet_customization import (
    DEFAULT_CRATER_COLOR,
    DEFAULT_MOUNTAIN_COLOR,
    DEFAULT_RING_COLOR,
)
from app.domain.planet_privacy import NAME_CLEARED, clear_stored_planet_names
from app.ports import PlanetRepository

logger = logging.getLogger(__name__)


def planet_id_from_name(filename: str) -> str:
    stem = Path(filename).name
    if stem.endswith(".drawing.json"):
        stem = stem[: -len(".drawing.json")]
    elif "." in stem:
        stem = stem.rsplit(".", 1)[0]
    return stem.split("_", 1)[0] if "_" in stem else stem


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as file:
        file.write(data)
        file.flush()
        # Without this a power cut can keep the name and lose the content.
        os.fsync(file.fileno())
    temporary.replace(path)


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"))


def _one_at_a_time(method):
    """Let a call finish before the next tablet, wall or manager call starts."""

    @functools.wraps(method)
    def alone(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)

    return alone


class FileSystemPlanetRepository(PlanetRepository):
    def __init__(
        self,
        directory: Path,
        gallery_size: int = GALLERY_LANE_COUNT,
        on_removed: Callable[[str], None] | None = None,
    ):
        """
        Args:
            directory: Folder that holds the planets.
            gallery_size: How many planets the wall shows, one per lane.
            on_removed: Called with the id of each planet that leaves the store,
                so pictures made from it can leave too.
        """
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._gallery_size = max(1, gallery_size)
        self._on_removed = on_removed or (lambda _planet_id: None)
        # Requests run on several threads. Without this, a launch could list a
        # planet that another launch was pruning, or take the lane it took.
        self._lock = threading.RLock()
        self._damaged: set[str] = set()

    @property
    def directory(self) -> Path:
        return self._directory

    def save(self, planet_id: str, display_name: str, image_bytes: bytes) -> Planet:
        return self.save_designed(
            planet_id=planet_id,
            display_name=display_name,
            image_bytes=image_bytes,
            style="classic",
            companions=(),
            ring_color=DEFAULT_RING_COLOR,
            crater_color=DEFAULT_CRATER_COLOR,
            mountain_color=DEFAULT_MOUNTAIN_COLOR,
            body_color=None,
        )

    def save_designed(
        self,
        planet_id: str,
        display_name: str,
        image_bytes: bytes,
        style: str,
        companions: tuple[str, ...],
        ring_color: str = DEFAULT_RING_COLOR,
        crater_color: str = DEFAULT_CRATER_COLOR,
        mountain_color: str = DEFAULT_MOUNTAIN_COLOR,
        body_color: str | None = None,
    ) -> Planet:
        return self._save_designed(
            planet_id=planet_id,
            display_name=display_name,
            image_bytes=image_bytes,
            style=style,
            companions=companions,
            ring_color=ring_color,
            crater_color=crater_color,
            mountain_color=mountain_color,
            body_color=body_color,
            drawing_manifest=None,
        )

    def save_designed_with_manifest(
        self,
        planet_id: str,
        display_name: str,
        image_bytes: bytes,
        style: str,
        companions: tuple[str, ...],
        drawing_manifest: dict,
        ring_color: str = DEFAULT_RING_COLOR,
        crater_color: str = DEFAULT_CRATER_COLOR,
        mountain_color: str = DEFAULT_MOUNTAIN_COLOR,
        body_color: str | None = None,
    ) -> Planet:
        return self._save_designed(
            planet_id=planet_id,
            display_name=display_name,
            image_bytes=image_bytes,
            style=style,
            companions=companions,
            ring_color=ring_color,
            crater_color=crater_color,
            mountain_color=mountain_color,
            body_color=body_color,
            drawing_manifest=drawing_manifest,
        )

    @_one_at_a_time
    def _save_designed(
        self,
        *,
        planet_id: str,
        display_name: str,
        image_bytes: bytes,
        style: str,
        companions: tuple[str, ...],
        ring_color: str,
        crater_color: str,
        mountain_color: str,
        body_color: str | None,
        drawing_manifest: dict | None,
    ) -> Planet:
        filename = build_stored_filename(planet_id, display_name)
        image_path = self._directory / filename
        orbit_slot = self._next_orbit_slot(planet_id)
        _atomic_write_bytes(image_path, image_bytes)

        planet = Planet(
            id=planet_id,
            filename=filename,
            display_name=display_name,
            created_at=image_path.stat().st_mtime,
            style=style,
            companions=companions,
            ring_color=ring_color,
            crater_color=crater_color,
            mountain_color=mountain_color,
            body_color=body_color,
            has_drawing_manifest=drawing_manifest is not None,
            orbit_slot=orbit_slot,
        )
        self._write_metadata(planet)
        if drawing_manifest is not None:
            self._write_drawing_manifest(planet, drawing_manifest)
        return planet

    def _write_metadata(self, planet: Planet) -> None:
        path = self._directory / planet.metadata_filename
        payload = {
            "name": planet.display_name,
            "style": planet.style,
            "companions": list(planet.companions),
            "ring_color": planet.ring_color,
            "crater_color": planet.crater_color,
            "mountain_color": planet.mountain_color,
        }
        if planet.body_color is not None:
            payload["body_color"] = planet.body_color
        if planet.orbit_slot is not None:
            payload["orbit_slot"] = planet.orbit_slot
        try:
            _atomic_write_text(path, json.dumps(payload, ensure_ascii=False))
        except OSError as e:
            logger.warning("Could not write metadata for %s: %s", planet.id, e)

    def _write_drawing_manifest(self, planet: Planet, manifest: dict) -> None:
        path = self._directory / planet.drawing_manifest_filename
        try:
            _atomic_write_text(
                path,
                json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
            )
        except OSError as e:
            logger.warning("Could not write drawing manifest for %s: %s", planet.id, e)
            raise

    @_one_at_a_time
    def latest(self) -> Planet | None:
        images = self._whole_images_newest_first()
        if not images:
            return None
        return self._to_planet(*images[0])

    @_one_at_a_time
    def recent(self, limit: int) -> list[Planet]:
        if limit <= 0:
            return []
        # Lanes belong to the whole gallery. Settle them before cutting the list.
        images = self._whole_images_newest_first()[: max(limit, self._gallery_size)]
        planets = self._give_each_a_lane([self._to_planet(*image) for image in images])
        return planets[:limit]

    @_one_at_a_time
    def stored_ids(self) -> set[str]:
        """The id of every planet in the store, in view or not."""
        return {planet_id_from_name(path.name) for path, _ in self._whole_images_newest_first()}

    def _whole_images_newest_first(self) -> list[tuple[Path, float]]:
        return [image for image in self._images_newest_first() if self._is_whole(image[0])]

    def _is_whole(self, path: Path) -> bool:
        """Whether there is a picture in the file. A power cut can leave it empty."""
        try:
            with path.open("rb") as file:
                if file.read(len(PNG_MAGIC)) == PNG_MAGIC:
                    return True
        except FileNotFoundError:
            return False
        except OSError:
            # Another program holds it for a moment. That says nothing about the picture.
            return True
        planet_id = planet_id_from_name(path.name)
        if planet_id not in self._damaged:
            self._damaged.add(planet_id)
            logger.warning("The picture of planet %s is damaged and is not shown", planet_id)
        return False

    def _images_newest_first(self) -> list[tuple[Path, float]]:
        """Each picture with its date."""
        dated: list[tuple[float, str, Path]] = []
        for path in self._directory.glob("*.png"):
            # The pack-up script renames planets from outside this process.
            with contextlib.suppress(FileNotFoundError):
                dated.append((path.stat().st_mtime, path.name, path))
        return [(path, date) for date, _name, path in sorted(dated, reverse=True)]

    def _to_planet(self, image_path: Path, created_at: float) -> Planet:
        stem = image_path.stem
        planet_id = stem.split("_", 1)[0] if "_" in stem else stem
        metadata = self._read_metadata(image_path)
        fallback_name = stem.split("_", 1)[1] if "_" in stem else stem

        if metadata.get(NAME_CLEARED) is True:
            display_name = ""
        else:
            raw_name = metadata.get("name")
            display_name = (
                raw_name.strip()
                if isinstance(raw_name, str) and raw_name.strip()
                else fallback_name
            )

        raw_style = metadata.get("style")
        style = (
            raw_style.strip().lower()
            if isinstance(raw_style, str) and raw_style.strip()
            else "classic"
        )

        raw_companions = metadata.get("companions")
        companions = (
            tuple(item for item in raw_companions if isinstance(item, str))
            if isinstance(raw_companions, list)
            else ()
        )

        ring_color = self._metadata_color(metadata, "ring_color", DEFAULT_RING_COLOR)
        crater_color = self._metadata_color(
            metadata,
            "crater_color",
            DEFAULT_CRATER_COLOR,
        )
        mountain_color = self._metadata_color(
            metadata,
            "mountain_color",
            DEFAULT_MOUNTAIN_COLOR,
        )
        raw_body_color = metadata.get("body_color")
        body_color = (
            raw_body_color.strip().lower()
            if isinstance(raw_body_color, str) and raw_body_color.strip()
            else None
        )
        manifest_path = self._directory / f"{stem}.drawing.json"

        return Planet(
            id=planet_id,
            filename=image_path.name,
            display_name=display_name,
            created_at=created_at,
            style=style,
            companions=companions,
            ring_color=ring_color,
            crater_color=crater_color,
            mountain_color=mountain_color,
            body_color=body_color,
            has_drawing_manifest=manifest_path.is_file(),
            orbit_slot=self._metadata_orbit_slot(metadata),
        )

    def _next_orbit_slot(self, planet_id: str) -> int:
        current = self.recent(self._gallery_size)
        if len(current) >= self._gallery_size:
            survivors = current[: self._gallery_size - 1]
        else:
            survivors = current
        taken = occupied_slots([planet.orbit_slot for planet in survivors])
        return assign_orbit_slot(planet_id, taken, self._gallery_size)

    def _give_each_a_lane(self, planets: list[Planet]) -> list[Planet]:
        """
        One lane per planet in view, and nobody on the wall moves for it.

        A planet can arrive here without a lane (older files) or with one that a
        newer planet has now (it was out of view, and a deletion brought it back).
        """
        taken: set[int] = set()
        homeless: list[Planet] = []
        for planet in planets[: self._gallery_size]:
            slot = planet.orbit_slot
            if slot is None or slot in taken or not 0 <= slot < self._gallery_size:
                homeless.append(planet)
            else:
                taken.add(slot)

        housed: dict[str, Planet] = {}
        for planet in reversed(homeless):
            slot = assign_orbit_slot(planet.id, taken, self._gallery_size)
            taken.add(slot)
            housed[planet.id] = replace(planet, orbit_slot=slot)
            self._write_metadata(housed[planet.id])
        return [housed.get(planet.id, planet) for planet in planets]

    @staticmethod
    def _metadata_orbit_slot(metadata: dict) -> int | None:
        raw = metadata.get("orbit_slot")
        if isinstance(raw, bool) or not isinstance(raw, int):
            return None
        return raw

    @staticmethod
    def _metadata_color(metadata: dict, key: str, default: str) -> str:
        raw = metadata.get(key)
        return raw.strip().lower() if isinstance(raw, str) and raw.strip() else default

    def _read_metadata(self, image_path: Path) -> dict:
        meta_path = self._directory / Path(image_path.name).with_suffix(".json").name
        if not meta_path.exists():
            return {}
        try:
            with meta_path.open("r", encoding="utf-8") as fh:
                payload = json.load(fh)
            return payload if isinstance(payload, dict) else {}
        except (OSError, ValueError) as e:
            logger.warning(
                "Could not read metadata for %s: %s",
                planet_id_from_name(image_path.name),
                e,
            )
            return {}

    def _remove(self, planet: Planet) -> None:
        for name in (
            planet.filename,
            planet.metadata_filename,
            planet.drawing_manifest_filename,
        ):
            (self._directory / name).unlink(missing_ok=True)
        self._on_removed(planet.id)

    @_one_at_a_time
    def delete(self, planet_id: str) -> Planet | None:
        for image in self._images_newest_first():
            planet = self._to_planet(*image)
            if planet.id != planet_id:
                continue
            try:
                self._remove(planet)
                logger.info("Deleted planet %s", planet.id)
            except OSError as e:
                logger.warning("Could not delete %s: %s", planet.id, e)
                return None
            return planet
        return None

    @_one_at_a_time
    def clear_names(self) -> int:
        """Blank every stored planet name. Drawings stay. Safe to call twice."""
        return clear_stored_planet_names(self._directory)

    @_one_at_a_time
    def clear(self) -> list[Planet]:
        removed: list[Planet] = []
        for image in self._images_newest_first():
            planet = self._to_planet(*image)
            try:
                self._remove(planet)
            except OSError as e:
                logger.warning("Could not clear %s: %s", planet.id, e)
                continue
            removed.append(planet)
        if removed:
            logger.info("Cleared %d planet(s)", len(removed))
        return removed

    def resolve_image(self, filename: str) -> Path | None:
        candidate = (self._directory / Path(filename).name).resolve()
        try:
            candidate.relative_to(self._directory.resolve())
        except ValueError:
            logger.warning("Rejected out-of-tree upload path: %s", filename)
            return None
        if not candidate.is_file():
            return None
        return candidate

    @_one_at_a_time
    def prune(self, keep: int) -> None:
        if keep <= 0:
            return
        for stale in self._images_newest_first()[keep:]:
            planet = self._to_planet(*stale)
            try:
                self._remove(planet)
                logger.info("Pruned old planet: %s", planet.id)
            except OSError as e:
                logger.warning("Could not prune %s: %s", planet.id, e)
