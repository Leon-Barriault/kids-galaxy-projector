"""QR enrollment, tablet registry, and the loopback setup page."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from app.api.auth import ClientRole
from app.api.container import ApiContainer
from app.domain.enrollment_errors import (
    EnrollmentRateLimitedError,
    ManagerAlreadyLinkedError,
    SetupLockedError,
)
from app.domain.room_host import tablet_facing_host
from app.i18n.catalog import negotiate, render

SETUP_PAGE = Path(__file__).resolve().parents[2] / "static" / "setup.html"
SETUP_CODE_HEADER = "x-kids-galaxy-setup-code"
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
    host = request.client.host if request.client else ""
    allowed = {"127.0.0.1", "::1"}
    if container.settings.is_development:
        allowed.add("testclient")
    if host not in allowed:
        raise HTTPException(status_code=404, detail="Not found")
    if request.headers.get("x-kids-galaxy-proxy") == "mtls-gateway":
        raise HTTPException(status_code=404, detail="Not found")


def _setup_csrf_ok(request: Request) -> bool:
    site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    origin = (request.headers.get("origin") or "").strip().rstrip("/")
    if site in {"same-origin", "none"}:
        return True
    return origin in LOOPBACK_ORIGINS


def _require_setup_auth(request: Request, container: ApiContainer) -> None:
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


def _qr_png(payload: str) -> bytes:
    try:
        import segno
    except ImportError as error:
        raise HTTPException(status_code=500, detail="QR encoder missing") from error
    buffer = io.BytesIO()
    segno.make(payload, error="m").save(buffer, kind="png", scale=8, border=2)
    return buffer.getvalue()


def _qr_png_b64(payload: str) -> str:
    import base64

    return base64.b64encode(_qr_png(payload)).decode("ascii")


def _mint_payload(container: ApiContainer, minted: dict) -> dict:
    minted["host"] = tablet_facing_host(container.settings.advertise_host)
    minted["port"] = 8443
    minted["qr_payload"] = (
        f"KG1|{minted['host']}|{minted['port']}|{minted['ca_fingerprint']}|"
        f"{minted['role']}|{minted['token']}"
    )
    minted["qr_png_base64"] = _qr_png_b64(minted["qr_payload"])
    return minted


def build_enrollment_router(container: ApiContainer) -> APIRouter:
    router = APIRouter()
    manager_only = container.authorizer.dependency(ClientRole.MANAGER)
    enrollment = container.enrollment

    @router.post("/api/enroll")
    async def enroll_tablet(body: EnrollRequest, request: Request):
        result = enrollment.enroll(body.token, body.csr)
        result.pop("token", None)
        return _no_store(result)

    @router.get("/api/enroll/ca")
    async def enroll_ca():
        return _no_store(
            {
                "ca_certificate": container.certificate_signer.room_ca_pem(),
                "enrollment_ca_certificate": container.certificate_signer.enrollment_ca_pem(),
                "ca_fingerprint": container.certificate_signer.ca_fingerprint_sha256(),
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
        enrollment.mark_seen(serial)
        return _no_store({"role": role.value if role else None, "serial": serial})

    @router.get("/api/admin/tablets", dependencies=[Depends(manager_only)])
    async def list_tablets(request: Request):
        language = negotiate(request.headers.get("accept-language"))
        return enrollment.list_tablets(language)

    @router.post("/api/admin/tablets/enroll-tokens", dependencies=[Depends(manager_only)])
    async def mint_manager_token(body: MintTokenRequest, request: Request):
        minted = enrollment.mint_token(body.role, cancel_existing_for_role=True)
        return _no_store(_mint_payload(container, minted))

    @router.delete("/api/admin/tablets/enroll-tokens", dependencies=[Depends(manager_only)])
    async def cancel_manager_tokens(role: str | None = None):
        return _no_store(enrollment.cancel_tokens(role))

    @router.post("/api/admin/tablets/{tablet_id}/remove", dependencies=[Depends(manager_only)])
    async def remove_tablet(tablet_id: str, request: Request):
        actor = container.authorizer.client_identity(request)
        return enrollment.remove_tablet(tablet_id, actor)

    @router.post("/api/admin/tablets/{tablet_id}/relink", dependencies=[Depends(manager_only)])
    async def relink_tablet(tablet_id: str, request: Request):
        minted = enrollment.prepare_relink(tablet_id)
        return _no_store(_mint_payload(container, minted))

    @router.get("/setup", response_class=HTMLResponse)
    async def setup_page(request: Request):
        _loopback_only(request, container)
        if not SETUP_PAGE.is_file():
            raise HTTPException(status_code=404, detail="Not found")
        return HTMLResponse(
            SETUP_PAGE.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-store"},
        )

    @router.get("/api/setup/status")
    async def setup_status(request: Request):
        _loopback_only(request, container)
        language = negotiate(request.headers.get("accept-language"))
        return _no_store(
            {
                "unlocked": enrollment.setup_is_unlocked(),
                "manager_linked": enrollment.manager_already_linked(),
                "title": render(language, "setup_page_title"),
            }
        )

    @router.post("/api/setup/enroll-tokens")
    async def setup_mint(body: MintTokenRequest, request: Request):
        _require_setup_auth(request, container)
        try:
            minted = enrollment.mint_setup_token(body.role)
        except SetupLockedError:
            raise
        except ManagerAlreadyLinkedError:
            raise
        except EnrollmentRateLimitedError:
            raise
        return _no_store(_mint_payload(container, minted))

    return router
