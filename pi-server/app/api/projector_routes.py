"""Projector page, live scene, SSE, uploads, and snapshot ingest."""

from html import escape

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse

from app.api.auth import ClientRole
from app.api.behavior_mapper import behavior_settings_to_payload, behavior_to_payload
from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.export_access import export_target
from app.api.http_errors import localized
from app.api.projector_assets import (
    BUILD_HEADER,
    NO_CACHE,
    render_projector_page,
)
from app.api.sse import build_planet_event_response


def _behavior_state_payload(state) -> dict:
    return {
        "effective": behavior_to_payload(state.effective),
        "settings": behavior_settings_to_payload(state.settings),
    }


def build_projector_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    projector_only = container.authorizer.dependency(ClientRole.PROJECTOR)
    projector_or_manager = container.authorizer.dependency(
        ClientRole.PROJECTOR,
        ClientRole.MANAGER,
    )

    @router.get("/", response_class=HTMLResponse, dependencies=[Depends(projector_only)])
    async def galaxy_page(request: Request):
        index_path = container.settings.static_dir / "index.html"
        if not index_path.exists():
            message = escape(localized(request, "galaxy_page_missing"))
            return HTMLResponse(f"<h1>{message}</h1>", status_code=404)
        if container.build_fingerprint is None:
            return FileResponse(index_path, headers={"Cache-Control": NO_CACHE})
        page = render_projector_page(
            index_path.read_text(encoding="utf-8"),
            container.build_fingerprint.current(),
        )
        return HTMLResponse(page, headers={"Cache-Control": NO_CACHE})

    @router.get("/api/current-planet", dependencies=[Depends(projector_or_manager)])
    async def current_planet():
        return container.get_current_planet.execute()

    @router.get("/api/scene", dependencies=[Depends(projector_or_manager)])
    async def current_scene():
        scene = container.get_current_scene.execute()
        return {"planets": [planet.to_payload() for planet in scene.planets]}

    @router.get("/api/behavior", dependencies=[Depends(projector_or_manager)])
    async def galaxy_behavior():
        return _behavior_state_payload(container.get_behavior.execute())

    @router.get("/api/planets", dependencies=[Depends(projector_or_manager)])
    async def planet_gallery(response: Response, limit: int | None = Query(default=None, ge=1)):
        # The wall re-reads the gallery on every reconnect, which is exactly when
        # an update has just happened. See ProjectorBuildWatcher.js.
        if container.build_fingerprint is not None:
            response.headers[BUILD_HEADER] = container.build_fingerprint.current()
        return container.list_recent_planets.execute(limit=limit)

    @router.put(
        "/api/admin/planets/{planet_id}/rendered-preview.png",
        dependencies=[Depends(projector_only)],
    )
    async def store_projector_preview(planet_id: str, request: Request):
        planet, _image_path = export_target(container, request, planet_id)
        content = await request.body()
        if len(content) > container.settings.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=localized(request, "snapshot_too_large"),
            )
        try:
            await run_blocking(
                container.export_renderer.store_projector_snapshot,
                planet,
                content,
            )
        except OSError as error:
            raise HTTPException(
                status_code=400,
                detail=localized(request, "snapshot_store_failed"),
            ) from error
        return {"status": "stored", "planet_id": planet.id, "source": "projector-webgl"}

    @router.get("/uploads/{filename}", dependencies=[Depends(projector_or_manager)])
    async def serve_upload(filename: str, request: Request):
        safe_name = filename.rsplit("/", 1)[-1]
        if not (safe_name.endswith(".png") or safe_name.endswith(".drawing.json")):
            raise HTTPException(
                status_code=404,
                detail=localized(request, "planet_not_found"),
            )
        path = container.repository.resolve_image(safe_name)
        if path is None:
            raise HTTPException(
                status_code=404,
                detail=localized(request, "planet_not_found"),
            )
        # Gallery eviction and clear-all can unlink the file after lookup.
        # FileResponse then raises and becomes HTTP 500; a missing planet is 404.
        try:
            content = await run_blocking(path.read_bytes)
        except FileNotFoundError:
            raise HTTPException(
                status_code=404,
                detail=localized(request, "planet_not_found"),
            ) from None
        media_type = "image/png" if safe_name.endswith(".png") else "application/json"
        return Response(content=content, media_type=media_type)

    @router.get("/api/events", dependencies=[Depends(projector_only)])
    async def planet_events(request: Request):
        return build_planet_event_response(
            request,
            container.publisher,
            container.get_current_planet,
        )

    return router
