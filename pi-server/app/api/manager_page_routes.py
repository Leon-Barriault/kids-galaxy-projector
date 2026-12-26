"""The manager page of the room computer: the page, its PIN and its lock.

The tools themselves are the routes the manager app uses. An open page gets the
manager role for them in ``AuthorizationPolicy``.
"""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.http_errors import localized
from app.api.local_page import (
    MANAGER_PAGE_COOKIE,
    has_own_address,
    require_this_computer,
    sent_by_own_page,
)
from app.api.projector_assets import render_projector_page

NO_STORE = {"Cache-Control": "no-store"}
# Children type the planet names, so this page runs its own scripts and no others.
PAGE_POLICY = "; ".join(
    [
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' blob: data:",
        "font-src 'self'",
        "connect-src 'self'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'none'",
    ]
)


class PinRequest(BaseModel):
    pin: str = Field(max_length=32)


def build_manager_page_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    access = container.manager_page

    def here(request: Request) -> None:
        require_this_computer(request, container.settings)
        if not has_own_address(request):
            raise HTTPException(status_code=404, detail="Not found")

    def own_page(request: Request) -> None:
        here(request)
        if not sent_by_own_page(request):
            raise HTTPException(status_code=403, detail=localized(request, "not_allowed"))

    def state(token: str | None) -> JSONResponse:
        return JSONResponse(asdict(access.status(token)), headers=NO_STORE)

    def opened(token: str) -> JSONResponse:
        answer = state(token)
        # A session cookie: it goes when the browser closes. The server keeps
        # the ten minutes, so nothing in the browser can stretch them.
        answer.set_cookie(MANAGER_PAGE_COOKIE, token, httponly=True, samesite="strict")
        return answer

    @router.get("/manager", response_class=HTMLResponse, dependencies=[Depends(here)])
    async def manager_page():
        page = container.settings.static_dir / "manager" / "index.html"
        if not page.is_file():
            raise HTTPException(status_code=404, detail="Not found")
        html = page.read_text(encoding="utf-8")
        if container.build_fingerprint is not None:
            html = render_projector_page(html, container.build_fingerprint.current())
        return HTMLResponse(html, headers={**NO_STORE, "Content-Security-Policy": PAGE_POLICY})

    @router.get("/api/manager-page/status", dependencies=[Depends(here)])
    async def page_status(request: Request):
        return state(request.cookies.get(MANAGER_PAGE_COOKIE))

    @router.post("/api/manager-page/pin", dependencies=[Depends(own_page)])
    async def choose_first_pin(body: PinRequest):
        return opened(await run_blocking(access.choose_pin, body.pin))

    @router.post("/api/manager-page/unlock", dependencies=[Depends(own_page)])
    async def unlock_page(body: PinRequest):
        return opened(await run_blocking(access.unlock, body.pin))

    @router.post("/api/manager-page/activity", dependencies=[Depends(own_page)])
    async def page_was_used(request: Request):
        token = request.cookies.get(MANAGER_PAGE_COOKIE)
        if not access.keep_open(token):
            raise HTTPException(status_code=403, detail=localized(request, "not_allowed"))
        return state(token)

    @router.post("/api/manager-page/lock", dependencies=[Depends(own_page)])
    async def lock_page(request: Request):
        access.lock(request.cookies.get(MANAGER_PAGE_COOKIE))
        answer = state(None)
        answer.delete_cookie(MANAGER_PAGE_COOKIE, httponly=True, samesite="strict")
        return answer

    return router
