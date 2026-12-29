"""Health and public galaxy identity."""

from fastapi import APIRouter

from app.api.blocking import run_blocking
from app.api.container import ApiContainer


def build_system_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    async def health():
        return {"status": "ok", "service": "kids-galaxy-projector"}

    @router.get("/api/galaxy")
    async def galaxy_identity():
        galaxy = await run_blocking(container.galaxy)
        return galaxy.to_payload()

    return router
