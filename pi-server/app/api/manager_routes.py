"""Manager administration, behaviour updates, and planet exports."""

from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.auth import ClientRole
from app.api.behavior_mapper import behavior_settings_to_payload, behavior_to_payload
from app.api.behavior_models import BehaviorUpdateRequest
from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.export_access import export_target
from app.i18n.catalog import negotiate


def _behavior_state_payload(state) -> dict:
    return {
        "effective": behavior_to_payload(state.effective),
        "settings": behavior_settings_to_payload(state.settings),
    }


def build_manager_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    manager_only = container.authorizer.dependency(ClientRole.MANAGER)

    @router.put("/api/behavior", dependencies=[Depends(manager_only)])
    async def update_galaxy_behavior(request: BehaviorUpdateRequest):
        current = container.get_behavior.execute().settings
        return _behavior_state_payload(
            container.update_behavior.execute(request.to_domain(current))
        )

    @router.get("/api/admin/room-health", dependencies=[Depends(manager_only)])
    async def room_health():
        return container.get_room_health.execute().to_payload()

    @router.get(
        "/api/admin/planets/{planet_id}/preview.png",
        dependencies=[Depends(manager_only)],
    )
    async def preview_planet(planet_id: str, request: Request):
        planet, image_path = export_target(container, request, planet_id)
        source = "webgl" if container.export_renderer.has_projector_snapshot(planet) else "fallback"
        content = await run_blocking(
            container.export_renderer.render_preview,
            planet,
            image_path,
        )
        return Response(
            content=content,
            media_type="image/png",
            headers={
                "Cache-Control": "no-store",
                "X-Kids-Galaxy-Render-Source": source,
            },
        )

    @router.get(
        "/api/admin/planets/{planet_id}/print.png",
        dependencies=[Depends(manager_only)],
    )
    async def print_planet_png(planet_id: str, request: Request):
        planet, image_path = export_target(container, request, planet_id)
        source = "webgl" if container.export_renderer.has_projector_snapshot(planet) else "fallback"
        content = await run_blocking(
            container.export_renderer.render_print_sheet,
            planet,
            image_path,
            locale=negotiate(request.headers.get("accept-language")),
        )
        return Response(
            content=content,
            media_type="image/png",
            headers={
                "Content-Disposition": f'inline; filename="{planet.id}_planet_print.png"',
                "X-Kids-Galaxy-Render-Source": source,
            },
        )

    @router.get(
        "/api/admin/planets/{planet_id}/print.pdf",
        dependencies=[Depends(manager_only)],
    )
    async def print_planet_pdf(planet_id: str, request: Request):
        planet, image_path = export_target(container, request, planet_id)
        source = "webgl" if container.export_renderer.has_projector_snapshot(planet) else "fallback"
        content = await run_blocking(
            container.export_renderer.render_print_pdf,
            planet,
            image_path,
            locale=negotiate(request.headers.get("accept-language")),
        )
        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'inline; filename="{planet.id}_planet_print.pdf"',
                "X-Kids-Galaxy-Render-Source": source,
            },
        )

    @router.get(
        "/api/admin/planets/{planet_id}/model.stl",
        dependencies=[Depends(manager_only)],
    )
    async def export_planet_stl(
        planet_id: str,
        request: Request,
        diameter_mm: float = Query(default=80.0, ge=40.0, le=200.0),
    ):
        planet, image_path = export_target(container, request, planet_id)
        content = await run_blocking(
            container.export_renderer.export_stl,
            planet,
            image_path,
            diameter_mm,
        )
        return Response(
            content=content,
            media_type="application/sla",
            headers={"Content-Disposition": f'attachment; filename="{planet.id}_planet.stl"'},
        )

    @router.delete("/api/planets", dependencies=[Depends(manager_only)])
    async def clear_planets_route():
        removed = container.clear_planets.execute()
        return {"status": "cleared", "removed": removed}

    @router.post("/api/planets/clear-names", dependencies=[Depends(manager_only)])
    async def clear_planet_names_route():
        """Blank planet names. Drawings stay. A second tap is the same result."""
        planets = container.clear_planet_names.execute()
        return {"status": "cleared", "planets": planets}

    @router.delete("/api/planets/{planet_id}", dependencies=[Depends(manager_only)])
    async def delete_planet_route(planet_id: str):
        planet = container.delete_planet.execute(planet_id)
        return {"status": "deleted", "planet_id": planet.id, "name": planet.display_name}

    return router
