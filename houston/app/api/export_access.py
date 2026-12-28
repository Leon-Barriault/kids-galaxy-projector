"""Shared lookup for manager/projector export routes."""

from pathlib import Path

from fastapi import HTTPException, Request

from app.api.container import ApiContainer
from app.api.http_errors import localized
from app.domain.planet import Planet


def export_target(
    container: ApiContainer,
    http_request: Request,
    planet_id: str,
) -> tuple[Planet, Path]:
    planet = container.get_planet.execute(planet_id)
    image_path = container.repository.resolve_image(planet.filename)
    if image_path is None:
        raise HTTPException(
            status_code=404,
            detail=localized(http_request, "planet_drawing_not_found"),
        )
    return planet, image_path
