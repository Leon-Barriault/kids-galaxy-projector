"""WebGL-backed print exports.

The projector browser is the only renderer that knows the complete final planet
object graph. It uploads a hero PNG after the Three.js pipeline has finished;
this adapter persists that image for previews and uses its planet pixels on the
print sheet. New kid-tablet lithophanes use the same vector drawing manifest as
WebGL, while image-only stored planets retain the legacy raster-analysis fallback.
"""

from __future__ import annotations

from pathlib import Path

from app.domain.planet import Planet
from app.infrastructure.manifest_lithophane_export import ManifestLithophaneExporter
from app.infrastructure.planet_export_renderer import PillowPlanetExportRenderer
from app.infrastructure.projector_snapshot_store import ProjectorSnapshotStore
from app.infrastructure.webgl_print_composer import WebglPrintComposer
from app.ports import PlanetExportRenderer


class WebglPlanetExportRenderer(PlanetExportRenderer):
    SNAPSHOT_SIZE = ProjectorSnapshotStore.SNAPSHOT_SIZE
    MAX_SNAPSHOT_BYTES = ProjectorSnapshotStore.MAX_SNAPSHOT_BYTES

    def __init__(
        self,
        snapshot_dir: Path,
        fallback: PillowPlanetExportRenderer | None = None,
    ) -> None:
        self._fallback = fallback or PillowPlanetExportRenderer()
        self._snapshots = ProjectorSnapshotStore(snapshot_dir)
        self._print = WebglPrintComposer(self._snapshots, self._fallback)
        self._lithophane = ManifestLithophaneExporter(self._fallback)
        self.snapshot_dir = self._snapshots.snapshot_dir

    def has_projector_snapshot(self, planet: Planet) -> bool:
        return self._snapshots.has_snapshot(planet)

    def store_projector_snapshot(self, planet: Planet, png_bytes: bytes) -> None:
        self._snapshots.store(planet, png_bytes)

    def discard_projector_snapshot(self, planet_id: str) -> None:
        self._snapshots.discard(planet_id)

    def keep_only_projector_snapshots(self, planet_ids: set[str]) -> None:
        self._snapshots.keep_only(planet_ids)

    def render_preview(self, planet: Planet, image_path: Path) -> bytes:
        snapshot = self._snapshots.read_png(planet)
        if snapshot is not None:
            return snapshot
        return self._fallback.render_preview(planet, image_path)

    def render_print_sheet(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        return self._print.render_print_sheet(planet, image_path, locale=locale)

    def render_print_pdf(
        self,
        planet: Planet,
        image_path: Path,
        *,
        locale: str = "en",
    ) -> bytes:
        return self._print.render_print_pdf(planet, image_path, locale=locale)

    def export_stl(self, planet: Planet, image_path: Path, diameter_mm: float) -> bytes:
        return self._lithophane.export_stl(planet, image_path, diameter_mm)
