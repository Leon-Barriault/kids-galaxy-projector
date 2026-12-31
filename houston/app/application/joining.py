"""New tablets that found the room by themselves, and the adult who lets them in."""

from __future__ import annotations

import logging
import secrets
import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime

from app.application.enrollment_use_cases import EnrollmentUseCases
from app.domain.enrollment import TabletRole, ensure_csr_size, ensure_role
from app.domain.joining import (
    COMMITMENT,
    DOOR_STAYS_OPEN,
    MAX_REQUESTS,
    JoinBusyError,
    JoinClosedError,
    JoinInvalidError,
    JoinRequest,
    JoinState,
    JoinUnknownError,
    join_number,
    keeps_its_word,
    new_word,
)

logger = logging.getLogger(__name__)


class Joining:
    """Everything lives in memory: after a restart a tablet simply asks again."""

    def __init__(
        self,
        enrollment: EnrollmentUseCases,
        *,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._enrollment = enrollment
        self._clock = clock
        self._requests: dict[str, JoinRequest] = {}
        self._open_until: dict[TabletRole, datetime] = {}
        self._lock = threading.Lock()

    # ---- the adult ----

    def watch(self, role_value: str) -> list[JoinRequest]:
        """The page is open. Tablets of this kind may ask for a little longer."""
        role = _role(role_value)
        with self._lock:
            now = self._tidy()
            self._open_until = {role: now + DOOR_STAYS_OPEN}
            return [
                request
                for request in self._requests.values()
                if request.role is role and request.state is JoinState.WAITING
            ]

    def allow(self, request_id: str, *, first_setup: bool = False) -> None:
        with self._lock:
            self._tidy()
            request = self._waiting(request_id)
            # Taken at once, so that a second press cannot make a second card.
            self._requests[request_id] = replace(request, state=JoinState.ALLOWED)
        try:
            mint = (
                self._enrollment.mint_setup_token
                if first_setup
                else lambda role: self._enrollment.mint_token(role, cancel_existing_for_role=True)
            )
            card = self._enrollment.enroll(mint(request.role.value)["token"], request.csr)
        except Exception:
            with self._lock:
                self._requests[request_id] = request
            raise
        with self._lock:
            self._requests[request_id] = replace(request, state=JoinState.ALLOWED, card=card)
        logger.info("A new tablet (%s) was allowed to join", request.role.value)

    def refuse(self, request_id: str) -> None:
        with self._lock:
            self._tidy()
            request = self._waiting(request_id)
            self._requests[request_id] = replace(request, state=JoinState.REFUSED)
        logger.info("A new tablet (%s) was not allowed to join", request.role.value)

    # ---- the tablet ----

    def ask(self, role_value: str, csr: str, commitment: str) -> JoinRequest:
        role = _role(role_value)
        try:
            ensure_csr_size(csr)
            csr.encode("ascii")
        except ValueError as error:
            raise JoinInvalidError() from error
        if not COMMITMENT.fullmatch(commitment):
            raise JoinInvalidError()
        with self._lock:
            now = self._tidy()
            if role not in self._open_until:
                raise JoinClosedError()
        fingerprint = self._enrollment.ensure_certificates_ready()
        with self._lock:
            self._tidy()
            if len(self._requests) >= MAX_REQUESTS:
                raise JoinBusyError()
            request = JoinRequest(
                request_id=secrets.token_urlsafe(16),
                role=role,
                csr=csr,
                commitment=commitment,
                room_word=new_word(),
                fingerprint=fingerprint,
                asked_at=now,
            )
            self._requests[request.request_id] = request
        return request

    def answer(self, request_id: str, tablet_word: str) -> JoinRequest:
        """The tablet shows its word, and then asks with it until an adult has decided."""
        with self._lock:
            self._tidy()
            request = self._requests.get(request_id)
            if request is None or not keeps_its_word(request, tablet_word):
                raise JoinUnknownError()
            if request.state is JoinState.ASKED:
                request = replace(
                    request,
                    state=JoinState.WAITING,
                    tablet_word=tablet_word,
                    number=join_number(
                        role=request.role,
                        fingerprint=request.fingerprint,
                        csr=request.csr,
                        tablet_word=tablet_word,
                        room_word=request.room_word,
                    ),
                )
                self._requests[request_id] = request
            return request

    # ---- both ----

    def _waiting(self, request_id: str) -> JoinRequest:
        request = self._requests.get(request_id)
        if request is None or request.state is not JoinState.WAITING:
            raise JoinUnknownError()
        return request

    def _tidy(self) -> datetime:
        now = self._clock()
        self._open_until = {role: end for role, end in self._open_until.items() if now < end}
        undecided = {JoinState.ASKED, JoinState.WAITING}
        self._requests = {
            request_id: request
            for request_id, request in self._requests.items()
            if not request.is_old(now)
            and (request.state not in undecided or request.role in self._open_until)
        }
        return now


def _role(value: str) -> TabletRole:
    try:
        return ensure_role(value)
    except ValueError as error:
        raise JoinInvalidError() from error
