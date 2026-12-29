"""The only routes that a phone reaches without a card, over a plain link."""

from __future__ import annotations

import re

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse

from app.api.blocking import run_blocking
from app.api.get_app_page import app_page, note_page
from app.application.app_sharing import AppSharing
from app.domain.app_sharing import download_name
from app.i18n.catalog import negotiate

ANDROID_APP = "application/vnd.android.package-archive"
APPLE = re.compile(r"\b(iPhone|iPad|iPod)\b")
#: A browser may fetch a large file in several pieces. The first one starts at zero.
FIRST_PIECE = re.compile(r"\s*bytes\s*=\s*0*-")


def build_get_app_router(sharing: AppSharing) -> APIRouter:
    router = APIRouter()

    @router.api_route("/get/{code}", methods=["GET", "HEAD"], include_in_schema=False)
    async def get_app_page(code: str, request: Request) -> Response:
        language = negotiate(request.headers.get("accept-language"))
        link = await run_blocking(sharing.find, code)
        if link is None:
            return note_page("closed", language, status_code=404)
        if APPLE.search(request.headers.get("user-agent") or ""):
            return note_page("apple", language)
        return app_page(link, sharing.seconds_left(link), code, language)

    @router.api_route("/get/{code}/{name}", methods=["GET", "HEAD"], include_in_schema=False)
    async def get_app_file(code: str, name: str, request: Request) -> Response:
        link = await run_blocking(sharing.find, code)
        if link is None or name != download_name(link.role) or not link.app.path.is_file():
            language = negotiate(request.headers.get("accept-language"))
            return note_page("closed", language, status_code=404)
        piece = request.headers.get("range")
        if request.method == "GET" and (piece is None or FIRST_PIECE.match(piece)):
            await run_blocking(sharing.count_download, code)
        return FileResponse(
            link.app.path,
            media_type=ANDROID_APP,
            filename=name,
            headers={"Cache-Control": "no-store"},
        )

    return router
