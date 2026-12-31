"""A tablet that has the app finds the room, and an adult lets it in.

Only `/api/join` answers without a card. The adult's side has the manager role, or on the
setup page the setup code of this computer.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.auth import ClientRole
from app.api.blocking import run_blocking
from app.api.container import ApiContainer
from app.api.enrollment_routes import require_setup_code
from app.application.joining import Joining
from app.domain.enrollment_errors import SetupLockedError
from app.domain.joining import JoinState


class AskRequest(BaseModel):
    role: str = Field(min_length=3, max_length=16)
    csr: str = Field(min_length=32, max_length=8192)
    commitment: str = Field(min_length=64, max_length=64)


class WordRequest(BaseModel):
    word: str = Field(min_length=32, max_length=32)


class WatchRequest(BaseModel):
    role: str = Field(min_length=3, max_length=16)


def build_join_router(container: ApiContainer, joining: Joining) -> APIRouter:
    def with_setup_code(request: Request) -> None:
        require_setup_code(request, container)
        if container.enrollment is None or not container.enrollment.setup_is_unlocked():
            raise SetupLockedError()

    router = APIRouter()

    @router.post("/api/join")
    async def ask_to_join(body: AskRequest):
        request = await run_blocking(joining.ask, body.role, body.csr, body.commitment)
        return _no_store({"id": request.request_id, "word": request.room_word})

    @router.post("/api/join/{request_id}")
    async def hear_the_answer(request_id: str, body: WordRequest):
        request = await run_blocking(joining.answer, request_id, body.word)
        if request.state is JoinState.ALLOWED and request.card is not None:
            return _no_store({"state": "allowed", **request.card})
        refused = request.state is JoinState.REFUSED
        return _no_store({"state": "refused" if refused else "waiting"})

    manager_only = container.authorizer.dependency(ClientRole.MANAGER)
    for prefix, guard, first in (
        ("/api/admin/join", manager_only, False),
        ("/api/setup/join", with_setup_code, True),
    ):
        router.include_router(
            _adult_routes(joining, first_setup=first),
            prefix=prefix,
            dependencies=[Depends(guard)],
        )
    return router


def _adult_routes(joining: Joining, *, first_setup: bool) -> APIRouter:
    router = APIRouter()

    @router.post("")
    async def watch(body: WatchRequest):
        requests = await run_blocking(joining.watch, body.role)
        return _no_store(
            {"requests": [{"id": item.request_id, "number": item.number} for item in requests]}
        )

    @router.post("/{request_id}/allow")
    async def allow(request_id: str):
        await run_blocking(joining.allow, request_id, first_setup=first_setup)
        return _no_store({"allowed": True})

    @router.post("/{request_id}/refuse")
    async def refuse(request_id: str):
        await run_blocking(joining.refuse, request_id)
        return _no_store({"refused": True})

    return router


def _no_store(payload: dict) -> JSONResponse:
    return JSONResponse(payload, headers={"Cache-Control": "no-store"})
