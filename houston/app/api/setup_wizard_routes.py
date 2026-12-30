"""Loopback routes for the first-run setup wizard."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.local_page import has_own_address, require_this_computer, sent_by_own_page
from app.domain.setup_wizard import SetupChoices

NO_STORE = {"Cache-Control": "no-store"}


class WizardSaveRequest(BaseModel):
    language: str = Field(min_length=2, max_length=8)
    system_name: str = Field(min_length=1, max_length=63)
    timezone: str = Field(min_length=1, max_length=64)
    # A page that was open before an update does not send it. The room then keeps its own.
    region: str | None = Field(default=None, min_length=1, max_length=16)
    calm_sky: bool
    network_mode: str = Field(min_length=4, max_length=16)
    step: str = Field(min_length=4, max_length=16)
    finished: bool = False


def build_setup_wizard_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    wizard = container.setup_wizard

    def here(request: Request) -> None:
        require_this_computer(request, container.settings)
        if not has_own_address(request):
            raise HTTPException(status_code=404, detail="Not found")

    def own_page(request: Request) -> None:
        here(request)
        if not sent_by_own_page(request):
            raise HTTPException(status_code=403, detail="Not found")

    @router.get("/api/setup/wizard")
    async def wizard_status(request: Request):
        here(request)
        if wizard is None:
            raise HTTPException(status_code=404, detail="Not found")
        payload = await run_blocking(wizard.status)
        return JSONResponse(payload, headers=NO_STORE)

    @router.post("/api/setup/wizard")
    async def wizard_save(body: WizardSaveRequest, request: Request):
        own_page(request)
        if wizard is None:
            raise HTTPException(status_code=404, detail="Not found")
        choices = SetupChoices(
            language=body.language,
            system_name=body.system_name,
            timezone=body.timezone,
            region=body.region or container.get_behavior.execute().settings.region,
            calm_sky=body.calm_sky,
            network_mode=body.network_mode,
            step=body.step,
            finished=body.finished,
        )
        payload = await run_blocking(wizard.save, choices)
        return JSONResponse(payload, headers=NO_STORE)

    return router
