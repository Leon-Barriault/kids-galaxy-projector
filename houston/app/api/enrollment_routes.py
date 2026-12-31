"""QR enrollment, tablet registry, and the loopback setup page."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.api.auth import ClientRole
from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.local_page import PAGE_POLICY, require_this_computer
from app.api.qr_code import qr_png_base64
from app.domain.room_host import tablet_facing_host
from app.i18n.catalog import negotiate, render

SETUP_PAGE = Path(__file__).resolve().parents[2] / "static" / "setup.html"
SETUP_CODE_HEADER = "x-kids-galaxy-setup-code"
DEVICE_NAME_HEADER = "x-kids-galaxy-device-name"
LOOPBACK_ORIGINS = {
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://[::1]:8000",
}


class EnrollRequest(BaseModel):
    token: str = Field(min_length=16, max_length=128)
    csr: str = Field(min_length=32, max_length=8192)


class MintTokenRequest(BaseModel):
    role: str = Field(min_length=3, max_length=16)


def _no_store(payload: dict, status_code: int = 200) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=payload,
        headers={"Cache-Control": "no-store"},
    )


def _loopback_only(request: Request, container: ApiContainer) -> None:
    require_this_computer(request, container.settings)


def _setup_csrf_ok(request: Request) -> bool:
    site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    origin = (request.headers.get("origin") or "").strip().rstrip("/")
    if site in {"same-origin", "none"}:
        return True
    return origin in LOOPBACK_ORIGINS


def require_setup_code(request: Request, container: ApiContainer) -> None:
    """For the setup page of this computer, once an adult typed the code of the setup command."""
    _loopback_only(request, container)
    if not _setup_csrf_ok(request):
        raise HTTPException(status_code=403, detail="Not found")
    presented = request.headers.get(SETUP_CODE_HEADER) or ""
    store = container.enrollment_store
    checker = getattr(store, "setup_code_matches", None)
    if checker is None or not checker(presented):
        recorder = getattr(store, "record_setup_failure", None)
        if recorder is not None:
            recorder()
        raise HTTPException(status_code=403, detail="Not found")
    reset = getattr(store, "reset_setup_failures", None)
    if reset is not None:
        reset()


def _mint_payload(container: ApiContainer, minted: dict) -> dict:
    minted["host"] = tablet_facing_host(container.settings.advertise_host)
    minted["port"] = 8443
    minted["qr_payload"] = (
        f"KG1|{minted['host']}|{minted['port']}|{minted['ca_fingerprint']}|"
        f"{minted['role']}|{minted['token']}"
    )
    minted["qr_png_base64"] = qr_png_base64(minted["qr_payload"])
    return minted


def build_enrollment_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    manager_only = container.authorizer.dependency(ClientRole.MANAGER)
    enrollment = container.enrollment

    @router.post("/api/enroll")
    async def enroll_tablet(body: EnrollRequest, request: Request):
        result = await run_blocking(enrollment.enroll, body.token, body.csr)
        result.pop("token", None)
        return _no_store(result)

    @router.get("/api/enroll/ca")
    async def enroll_ca():
        fingerprint = await run_blocking(enrollment.ensure_certificates_ready)
        return _no_store(
            {
                "ca_certificate": enrollment.room_ca_pem(),
                "enrollment_ca_certificate": enrollment.enrollment_ca_pem(),
                "ca_fingerprint": fingerprint,
            }
        )

    @router.get("/api/session")
    async def session_status(request: Request):
        serial = container.authorizer.client_identity(request)
        if serial and enrollment.is_revoked(serial):
            raise HTTPException(
                status_code=403,
                detail=render(
                    negotiate(request.headers.get("accept-language")),
                    "tablet_removed",
                ),
            )
        role = container.authorizer.role_for(request)
        if container.authorizer.enabled and role not in {ClientRole.KID, ClientRole.MANAGER}:
            raise HTTPException(
                status_code=403,
                detail=render(
                    negotiate(request.headers.get("accept-language")),
                    "not_allowed",
                ),
            )
        device_name = unquote(request.headers.get(DEVICE_NAME_HEADER) or "")
        await run_blocking(enrollment.mark_seen, serial, device_name)
        return _no_store({"role": role.value if role else None, "serial": serial})

    @router.get("/api/admin/tablets", dependencies=[Depends(manager_only)])
    async def list_tablets(request: Request):
        language = negotiate(request.headers.get("accept-language"))
        return await run_blocking(enrollment.list_tablets, language)

    @router.post("/api/admin/tablets/enroll-tokens", dependencies=[Depends(manager_only)])
    async def mint_manager_token(body: MintTokenRequest, request: Request):
        minted = await run_blocking(enrollment.mint_token, body.role, cancel_existing_for_role=True)
        return _no_store(_mint_payload(container, minted))

    @router.delete("/api/admin/tablets/enroll-tokens", dependencies=[Depends(manager_only)])
    async def cancel_manager_tokens(role: str | None = None):
        return _no_store(await run_blocking(enrollment.cancel_tokens, role))

    @router.delete("/api/admin/tablets/removed", dependencies=[Depends(manager_only)])
    async def forget_removed_tablets():
        return await run_blocking(enrollment.forget_removed_tablets)

    @router.post("/api/admin/tablets/{tablet_id}/remove", dependencies=[Depends(manager_only)])
    async def remove_tablet(tablet_id: str, request: Request):
        actor = container.authorizer.client_identity(request)
        return await run_blocking(enrollment.remove_tablet, tablet_id, actor)

    @router.post("/api/admin/tablets/{tablet_id}/relink", dependencies=[Depends(manager_only)])
    async def relink_tablet(tablet_id: str, request: Request):
        minted = await run_blocking(enrollment.prepare_relink, tablet_id)
        return _no_store(_mint_payload(container, minted))

    @router.get("/setup", response_class=HTMLResponse)
    async def setup_page(request: Request):
        _loopback_only(request, container)
        if not SETUP_PAGE.is_file():
            raise HTTPException(status_code=404, detail="Not found")
        return HTMLResponse(
            SETUP_PAGE.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-store", "Content-Security-Policy": PAGE_POLICY},
        )

    @router.get("/api/setup/status")
    async def setup_status(request: Request):
        _loopback_only(request, container)
        language = negotiate(request.headers.get("accept-language"))
        return _no_store(
            {
                "unlocked": enrollment.setup_is_unlocked(),
                "manager_linked": enrollment.manager_already_linked(),
                "tablets_linked": enrollment.linked_tablet_count(),
                "title": render(language, "setup_page_title"),
            }
        )

    @router.post("/api/setup/unlock")
    async def setup_unlock(request: Request):
        """Open the first pairing window from the loopback setup page.

        Only a fresh room with no manager tablet may do this. After a manager
        exists, pairing is reopened by the elevated Windows script or the Linux
        enroll command, which write the same unlock the service already trusts.
        """
        _loopback_only(request, container)
        if not _setup_csrf_ok(request):
            raise HTTPException(status_code=403, detail="Not found")
        if enrollment.manager_already_linked():
            raise HTTPException(status_code=409, detail="Not found")
        await run_blocking(enrollment.unlock_setup)
        store = container.enrollment_store
        code = store.setup_code() if store is not None else ""
        return _no_store({"unlocked": True, "setup_code": code})

    @router.post("/api/setup/enroll-tokens")
    async def setup_mint(body: MintTokenRequest, request: Request):
        require_setup_code(request, container)
        minted = await run_blocking(enrollment.mint_setup_token, body.role)
        return _no_store(_mint_payload(container, minted))

    return router
