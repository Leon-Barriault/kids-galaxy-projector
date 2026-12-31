"""A new tablet asks to join, and an adult compares one number.

The tablet has never seen this room, so nothing on the network proves who answers it.
Both sides therefore work out the same six digits from everything they told each other:
the certificate of the room, the key of the tablet and a random word from each. Somebody
in between would have another certificate or another key, so the two numbers would differ.

The tablet first sends only the hash of its word and shows it after the room has sent its
own. Without that, somebody in between could try words until the numbers happen to match.
`JoinNumber.kt` in the apps does the same sum.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from app.domain.enrollment import TabletRole
from app.domain.errors import DomainError, NotFoundError, RateLimitedError, ValidationError

#: The page "Add a tablet" asks every few seconds. When it is left, nobody can ask any more.
DOOR_STAYS_OPEN = timedelta(seconds=15)
REQUEST_LIFETIME = timedelta(minutes=3)
MAX_REQUESTS = 4
WORD = re.compile(r"[0-9a-f]{32}")
COMMITMENT = re.compile(r"[0-9a-f]{64}")


class JoinState(StrEnum):
    ASKED = "asked"
    WAITING = "waiting"
    ALLOWED = "allowed"
    REFUSED = "refused"


class JoinClosedError(DomainError):
    """No adult has the page "Add a tablet" open for this kind of tablet."""

    default_message_key = "join_closed"
    error_code = "join_closed"


class JoinBusyError(RateLimitedError):
    default_message_key = "too_many_attempts"


class JoinUnknownError(NotFoundError):
    default_message_key = "join_gone"


class JoinInvalidError(ValidationError):
    default_message_key = "enroll_failed"


@dataclass(frozen=True)
class JoinRequest:
    request_id: str
    role: TabletRole
    csr: str
    commitment: str
    room_word: str
    fingerprint: str
    asked_at: datetime
    state: JoinState = JoinState.ASKED
    tablet_word: str = ""
    number: str = ""
    #: What the tablet gets once an adult allowed it.
    card: dict | None = None

    def is_old(self, now: datetime) -> bool:
        return now >= self.asked_at + REQUEST_LIFETIME


def new_word() -> str:
    return secrets.token_hex(16)


def commitment_of(word: str) -> str:
    return hashlib.sha256(word.encode("ascii")).hexdigest()


def keeps_its_word(request: JoinRequest, word: str) -> bool:
    return bool(WORD.fullmatch(word)) and hmac.compare_digest(
        commitment_of(word), request.commitment
    )


def join_number(
    *, role: TabletRole, fingerprint: str, csr: str, tablet_word: str, room_word: str
) -> str:
    """Six digits that both screens show."""
    parts = (
        "KG-JOIN-1",
        role.value,
        fingerprint.lower(),
        hashlib.sha256(csr.encode("utf-8")).hexdigest(),
        tablet_word,
        room_word,
    )
    digest = hashlib.sha256("\n".join(parts).encode("ascii")).digest()
    return f"{int.from_bytes(digest[:7], 'big') % 1_000_000:06d}"
