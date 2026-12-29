"""Record tablet presence and failed requests for the manager health view."""

from __future__ import annotations

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.api.auth import AuthorizationPolicy, ClientRole
from app.api.client_identity import client_key
from app.api.link_privacy import without_code
from app.api.local_page import MANAGER_PAGE_COOKIE
from app.ports import RoomHealthRecorder

# What only the wall asks for. The gallery and the settings are also read by the
# manager page of this computer, and /health by Docker every ten seconds.
WALL_PATHS = frozenset({"/", "/api/events"})


def _role_for_presence(request: Request, authorizer: AuthorizationPolicy) -> str | None:
    path = request.url.path
    role = authorizer.role_for(request)
    if role in {ClientRole.KID, ClientRole.MANAGER}:
        return role.value
    if path in WALL_PATHS and (role is ClientRole.PROJECTOR or not authorizer.enabled):
        return ClientRole.PROJECTOR.value
    if authorizer.enabled or MANAGER_PAGE_COOKIE in request.cookies:
        return None
    if path.startswith("/api/upload"):
        return ClientRole.KID.value
    if path.startswith("/api/admin") or (path == "/api/behavior" and request.method == "PUT"):
        return ClientRole.MANAGER.value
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
        path = without_code(request.url.path)
        # An old download link is not a fault of the room.
        if status_code >= (400 if path == request.url.path else 500):
            self._recorder.note_error(status_code, path, now)
