"""Kid-tablet upload route."""

from __future__ import annotations

import logging
from functools import partial

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from app.api.auth import ClientRole
from app.api.blocking import run_blocking
from app.api.client_identity import client_key
from app.api.container import ApiContainer
from app.api.http_errors import localized
from app.api.planet_names import authored_or_default_planet_name
from app.domain.drawing_manifest import MAX_MANIFEST_BYTES
from app.domain.image_rules import ensure_size_within
from app.domain.planet_customization import (
    DEFAULT_CRATER_COLOR,
    DEFAULT_MOUNTAIN_COLOR,
    DEFAULT_RING_COLOR,
)

logger = logging.getLogger(__name__)


def build_kid_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    kid_only = container.authorizer.dependency(ClientRole.KID)

    @router.post("/api/upload", dependencies=[Depends(kid_only)])
    async def upload_planet(
        request: Request,
        file: UploadFile = File(...),
        manifest: UploadFile = File(...),
        name: str = Form(""),
        style: str = Form("classic"),
        companions: str = Form(""),
        body_color: str | None = Form(None),
        ring_color: str = Form(DEFAULT_RING_COLOR),
        crater_color: str = Form(DEFAULT_CRATER_COLOR),
        mountain_color: str = Form(DEFAULT_MOUNTAIN_COLOR),
    ):
        if file.size is not None:
            ensure_size_within(file.size, container.settings.max_file_size)
        content = await file.read(container.settings.max_file_size + 1)

        if manifest.size is not None and manifest.size > MAX_MANIFEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail=localized(request, "manifest_too_large"),
            )
        manifest_content = await manifest.read(MAX_MANIFEST_BYTES + 1)
        raw_name = authored_or_default_planet_name(request, name)

        planet = await run_blocking(
            partial(
                container.submit_planet.execute,
                image_bytes=content,
                content_type=file.content_type,
                raw_name=raw_name,
                raw_style=style,
                raw_companions=companions,
                raw_body_color=body_color,
                raw_ring_color=ring_color,
                raw_crater_color=crater_color,
                raw_mountain_color=mountain_color,
                drawing_manifest_bytes=manifest_content,
                client_key=client_key(request, container.authorizer),
                max_size=container.settings.max_file_size,
                max_dimension=container.settings.max_dimension,
                target_size=container.settings.texture_size,
            )
        )

        logger.info(
            "Planet received from %s: %s (%s)",
            client_key(request, container.authorizer),
            planet.id,
            planet.style,
        )
        return {
            "status": "success",
            "message": localized(request, "upload_success"),
            "planet_id": planet.id,
            "name": planet.display_name,
            "url": planet.url,
            "style": planet.style,
            "companions": list(planet.companions),
            "body_color": planet.body_color,
            "ring_color": planet.ring_color,
            "crater_color": planet.crater_color,
            "mountain_color": planet.mountain_color,
            "drawing_manifest_url": planet.drawing_manifest_url,
        }

    return router
