"""WebGL exports compose fallback, snapshot, print, and lithophane collaborators."""

from app.infrastructure.manifest_lithophane_export import ManifestLithophaneExporter
from app.infrastructure.planet_export_renderer import PillowPlanetExportRenderer
from app.infrastructure.projector_snapshot_store import ProjectorSnapshotStore
from app.infrastructure.webgl_planet_export_renderer import WebglPlanetExportRenderer
from app.infrastructure.webgl_print_composer import WebglPrintComposer
from app.ports import PlanetExportRenderer


def test_webgl_renderer_composes_collaborators_instead_of_inheriting_pillow(tmp_path):
    renderer = WebglPlanetExportRenderer(tmp_path / "snapshots")

    assert isinstance(renderer, PlanetExportRenderer)
    assert not isinstance(renderer, PillowPlanetExportRenderer)
    assert isinstance(renderer._fallback, PillowPlanetExportRenderer)
    assert isinstance(renderer._snapshots, ProjectorSnapshotStore)
    assert isinstance(renderer._print, WebglPrintComposer)
    assert isinstance(renderer._lithophane, ManifestLithophaneExporter)
