"""Map domain failures onto HTTP responses.

Route handlers raise DomainError (and subclasses) and let this module translate
them. Status codes and localized ``detail`` strings stay identical to the
previous per-handler try/except mapping.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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


def install_domain_error_handler(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
