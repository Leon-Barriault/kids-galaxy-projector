"""
Filesystem-backed planet repository.

Layout: `<id>_<safe name>.png` alongside `<id>_<safe name>.json`. New kid-tablet
uploads also include `<id>_<safe name>.drawing.json`, a vector sidecar that
preserves background colour and authored brush paths without changing the
backward-compatible metadata file used by older planets.
"""

import json
import logging
from pathlib import Path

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
    temporary.write_bytes(data)
    temporary.replace(path)


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"))


class FileSystemPlanetRepository(PlanetRepository):
    def __init__(self, directory: Path, gallery_size: int = GALLERY_LANE_COUNT):
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)
        self._gallery_size = max(1, gallery_size)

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

    def latest(self) -> Planet | None:
        images = self._images_newest_first()
        if not images:
            return None
        return self._to_planet(images[0])

    def recent(self, limit: int) -> list[Planet]:
        if limit <= 0:
            return []
        planets = [self._to_planet(image) for image in self._images_newest_first()[:limit]]
        return self._backfill_orbit_slots(planets)

    def _images_newest_first(self) -> list[Path]:
        return sorted(
            self._directory.glob("*.png"),
            key=lambda p: (p.stat().st_mtime, p.name),
            reverse=True,
        )

    def _to_planet(self, image_path: Path) -> Planet:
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
            created_at=image_path.stat().st_mtime,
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

    def _backfill_orbit_slots(self, planets: list[Planet]) -> list[Planet]:
        gallery = planets[: self._gallery_size]
        if all(planet.orbit_slot is not None for planet in gallery):
            return planets
        assigned: list[Planet] = []
        taken: set[int] = set()
        for planet in reversed(gallery):
            slot = planet.orbit_slot
            if slot is None or slot in taken or not 0 <= slot < self._gallery_size:
                slot = assign_orbit_slot(planet.id, taken, self._gallery_size)
                planet = Planet(
                    id=planet.id,
                    filename=planet.filename,
                    display_name=planet.display_name,
                    created_at=planet.created_at,
                    style=planet.style,
                    companions=planet.companions,
                    ring_color=planet.ring_color,
                    crater_color=planet.crater_color,
                    mountain_color=planet.mountain_color,
                    body_color=planet.body_color,
                    has_drawing_manifest=planet.has_drawing_manifest,
                    orbit_slot=slot,
                )
                self._write_metadata(planet)
            taken.add(slot)
            assigned.append(planet)
        assigned.reverse()
        return assigned + planets[self._gallery_size :]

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

    def _remove_sidecars(self, planet: Planet) -> None:
        (self._directory / planet.metadata_filename).unlink(missing_ok=True)
        (self._directory / planet.drawing_manifest_filename).unlink(missing_ok=True)

    def delete(self, planet_id: str) -> Planet | None:
        for image_path in self._images_newest_first():
            planet = self._to_planet(image_path)
            if planet.id != planet_id:
                continue
            try:
                image_path.unlink(missing_ok=True)
                self._remove_sidecars(planet)
                logger.info("Deleted planet %s", planet.id)
            except OSError as e:
                logger.warning("Could not delete %s: %s", planet.id, e)
                return None
            return planet
        return None

    def clear_names(self) -> int:
        """Blank every stored planet name. Drawings stay. Safe to call twice."""
        return clear_stored_planet_names(self._directory)

    def clear(self) -> list[Planet]:
        removed: list[Planet] = []
        for image_path in self._images_newest_first():
            planet = self._to_planet(image_path)
            try:
                image_path.unlink(missing_ok=True)
                self._remove_sidecars(planet)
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

    def prune(self, keep: int) -> None:
        if keep <= 0:
            return
        for stale in self._images_newest_first()[keep:]:
            planet = self._to_planet(stale)
            try:
                stale.unlink(missing_ok=True)
                self._remove_sidecars(planet)
                logger.info("Pruned old planet: %s", planet.id)
            except OSError as e:
                logger.warning("Could not prune %s: %s", planet.id, e)
