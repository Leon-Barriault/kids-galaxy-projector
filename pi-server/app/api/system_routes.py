"""Health and public galaxy identity."""

from fastapi import APIRouter

from app.api.container import ApiContainer


def build_system_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    async def health():
        return {"status": "ok", "service": "kids-galaxy-projector"}

    @router.get("/api/galaxy")
    async def galaxy_identity():
        return container.settings_galaxy.to_payload()

    return router
