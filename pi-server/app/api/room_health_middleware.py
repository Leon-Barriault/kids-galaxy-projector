"""Record tablet presence and failed requests for the manager health view."""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.api.auth import AuthorizationPolicy, ClientRole
from app.api.client_identity import client_key
from app.ports import RoomHealthRecorder


def _role_for_presence(request: Request, authorizer: AuthorizationPolicy) -> str | None:
    role = authorizer.role_for(request)
    if role is not None:
        return role.value
    if authorizer.enabled:
        return None
    path = request.url.path
    if path.startswith("/api/upload"):
        return ClientRole.KID.value
    if path.startswith("/api/admin") or (path == "/api/behavior" and request.method == "PUT"):
        return ClientRole.MANAGER.value
    if path in {"/", "/api/events", "/api/scene", "/api/planets", "/api/behavior"}:
        return ClientRole.PROJECTOR.value
    return None


class RoomHealthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, recorder: RoomHealthRecorder, authorizer: AuthorizationPolicy):
        super().__init__(app)
        self._recorder = recorder
        self._authorizer = authorizer

    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            response = await call_next(request)
        except Exception:
            # The 500 is written further out, after this. It is the one error
            # that is always ours, so the manager has to see it.
            self._note(request, 500)
            raise
        self._note(request, response.status_code)
        return response

    def _note(self, request: Request, status_code: int) -> None:
        now = time.time()
        role = _role_for_presence(request, self._authorizer)
        if role is not None:
            self._recorder.note_client(role, client_key(request, self._authorizer), now)
        if status_code >= 400:
            self._recorder.note_error(status_code, request.url.path, now)
