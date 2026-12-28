"""HTTP layer: translate requests into application use cases.

This module is deliberately thin. Persona-specific routers live beside it;
``build_router`` wires them from one dependency container. DomainError mapping
is centralized in ``app.api.http_errors``.
"""

from fastapi import APIRouter

from app.api.client_identity import client_key
from app.api.container import ApiContainer
from app.api.enrollment_routes import build_enrollment_router
from app.api.kid_routes import build_kid_router
from app.api.manager_page_routes import build_manager_page_router
from app.api.manager_routes import build_manager_router
from app.api.projector_routes import build_projector_router
from app.api.setup_wizard_routes import build_setup_wizard_router
from app.api.system_routes import build_system_router

__all__ = ["ApiContainer", "build_router", "client_key"]


def build_router(
    container: ApiContainer | None = None,
    **dependencies: object,
) -> APIRouter:
    if container is None:
        container = ApiContainer(**dependencies)  # type: ignore[arg-type]
    router = APIRouter()
    router.include_router(build_system_router(container))
    router.include_router(build_projector_router(container))
    router.include_router(build_kid_router(container))
    router.include_router(build_manager_router(container))
    router.include_router(build_manager_page_router(container))
    router.include_router(build_setup_wizard_router(container))
    if container.enrollment is not None:
        router.include_router(build_enrollment_router(container))
    return router
