"""Manifest-faithful spherical lithophane export."""

from __future__ import annotations

import io
import math
import struct
from pathlib import Path

from app.domain.planet import Planet
from app.infrastructure.manifest_lithophane import (
    load_manifest_for_image,
    manifest_relief_sampler,
)
from app.infrastructure.planet_export_renderer import PillowPlanetExportRenderer


class ManifestLithophaneExporter:
    def __init__(self, fallback: PillowPlanetExportRenderer) -> None:
        self._fallback = fallback

    def export_stl(self, planet: Planet, image_path: Path, diameter_mm: float) -> bytes:
        """Generate manifest-faithful lithophane relief when vector intent exists."""
        manifest = load_manifest_for_image(image_path)
        if manifest is None:
            return self._fallback.export_stl(planet, image_path, diameter_mm)
        relief_at = manifest_relief_sampler(manifest)
        mesh = self._fallback

        max_outer_radius = diameter_mm / 2.0
        inner_radius = max_outer_radius - mesh.LITHOPHANE_MAX_WALL_MM
        opening_latitude = math.radians(mesh.LITHOPHANE_OPENING_LATITUDE_DEGREES)

        outer_rows: list[list[tuple[float, float, float]]] = []
        inner_rows: list[list[tuple[float, float, float]]] = []
        for lat_index in range(mesh.LAT_SEGMENTS + 1):
            progress = lat_index / mesh.LAT_SEGMENTS
            latitude = opening_latitude + (math.pi / 2.0 - opening_latitude) * progress
            cos_lat = math.cos(latitude)
            sin_lat = math.sin(latitude)
            outer_row: list[tuple[float, float, float]] = []
            inner_row: list[tuple[float, float, float]] = []
            for lon_index in range(mesh.LON_SEGMENTS):
                longitude = -math.pi + math.tau * lon_index / mesh.LON_SEGMENTS
                artwork = relief_at(latitude, longitude)
                wall = mesh.LITHOPHANE_MIN_WALL_MM + artwork * (
                    mesh.LITHOPHANE_MAX_WALL_MM - mesh.LITHOPHANE_MIN_WALL_MM
                )
                outer_radius = inner_radius + wall
                direction = (
                    math.sin(longitude) * cos_lat,
                    sin_lat,
                    math.cos(longitude) * cos_lat,
                )
                outer_row.append(
                    (
                        direction[0] * outer_radius,
                        direction[1] * outer_radius,
                        direction[2] * outer_radius,
                    )
                )
                inner_row.append(
                    (
                        direction[0] * inner_radius,
                        direction[1] * inner_radius,
                        direction[2] * inner_radius,
                    )
                )
            outer_rows.append(outer_row)
            inner_rows.append(inner_row)

        triangles = mesh._shell_triangles(outer_rows, inner_rows)
        output = io.BytesIO()
        header = f"Kids Galaxy {planet.id} manifest spherical lithophane".encode("ascii")[:80]
        output.write(header.ljust(80, b"\0"))
        output.write(struct.pack("<I", len(triangles)))
        for a, b, c in triangles:
            normal = mesh._normal(a, b, c)
            output.write(struct.pack("<12fH", *normal, *a, *b, *c, 0))
        return output.getvalue()
