"""Map domain failures onto HTTP responses.

Route handlers raise DomainError (and subclasses) and let this module translate
them. Status codes and localized ``detail`` strings stay identical to the
previous per-handler try/except mapping.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.app_sharing import AppSharingError
from app.domain.enrollment_errors import (
    EnrollmentCertificatesUnavailableError,
    LastManagerError,
    ManagerAlreadyLinkedError,
    RoomCertificateExpiredError,
    SetupLockedError,
    TokenExpiredError,
    TokenUnknownError,
    TokenUsedError,
)
from app.domain.errors import DomainError, NotFoundError, RateLimitedError, ValidationError
from app.domain.joining import JoinClosedError
from app.domain.manager_page import NoPinYetError, PinAlreadyChosenError, WrongPinError
from app.i18n.catalog import negotiate, public_message, render


def localized(request: Request, key: str, **params: object) -> str:
    return render(negotiate(request.headers.get("accept-language")), key, **params)


def detail_for(request: Request, error: DomainError) -> str:
    return public_message(
        request.headers.get("accept-language"),
        message_key=error.message_key,
        message_params=error.message_params,
        fallback=error.user_message,
    )


def status_for(error: DomainError) -> int:
    if isinstance(error, RateLimitedError):
        return 429
    if isinstance(error, (TokenUsedError, TokenExpiredError, TokenUnknownError, WrongPinError)):
        return 403
    if isinstance(
        error,
        (
            AppSharingError,
            JoinClosedError,
            LastManagerError,
            ManagerAlreadyLinkedError,
            NoPinYetError,
            PinAlreadyChosenError,
            SetupLockedError,
        ),
    ):
        return 409
    if isinstance(error, ValidationError):
        return 400
    if isinstance(error, NotFoundError):
        return 404
    if isinstance(error, (EnrollmentCertificatesUnavailableError, RoomCertificateExpiredError)):
        return 503
    return 500


async def domain_error_handler(request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, DomainError):
        raise error
    payload = {"detail": detail_for(request, error)}
    if error.error_code:
        payload["code"] = error.error_code
    headers = {}
    if status_for(error) == 503:
        headers["Cache-Control"] = "no-store"
    return JSONResponse(
        status_code=status_for(error),
        content=payload,
        headers=headers,
    )


def _wants_html(request: Request) -> bool:
    return "text/html" in (request.headers.get("accept") or "").lower()


def _is_page_path(path: str) -> bool:
    return not path.startswith(("/api/", "/uploads/", "/static/")) and path != "/health"


def tablet_door_page(request: Request) -> str:
    language = negotiate(request.headers.get("accept-language"))
    title = render(language, "tablet_door_title")
    why = render(language, "tablet_door_why")
    link = render(language, "tablet_door_link")
    return (
        "<!DOCTYPE html><html lang='"
        + language
        + "'><head><meta charset='utf-8'>"
        + "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        + f"<title>{title}</title></head><body>"
        + f"<h1>{title}</h1><p>{why}</p><p>{link}</p>"
        + "</body></html>"
    )


async def browser_http_error_handler(request: Request, error: Exception):
    if not isinstance(error, StarletteHTTPException):
        raise error
    if (
        error.status_code == 403
        and request.method in {"GET", "HEAD"}
        and _wants_html(request)
        and _is_page_path(request.url.path)
    ):
        return HTMLResponse(
            tablet_door_page(request),
            status_code=403,
            headers={"Cache-Control": "no-store"},
        )
    return await http_exception_handler(request, error)


def install_domain_error_handler(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(StarletteHTTPException, browser_http_error_handler)
