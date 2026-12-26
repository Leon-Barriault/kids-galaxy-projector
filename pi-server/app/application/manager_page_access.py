"""Open, keep open and lock the manager page of the room computer."""

import hashlib
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace

from app.domain.manager_page import (
    IDLE_SECONDS,
    TRIES,
    NoPinYetError,
    PinAlreadyChosenError,
    PinRecord,
    PinWaitError,
    WrongPinError,
    choose_pin,
    read_pin,
)
from app.ports import PinHasher, PinStore


@dataclass(frozen=True)
class ManagerPageStatus:
    pin_chosen: bool
    unlocked: bool
    tries_left: int
    wait_seconds: int
    locks_in_seconds: int


@dataclass(frozen=True)
class _OpenPage:
    chosen: str
    last_used: float


class ManagerPageAccess:
    """One PIN, and the pages it has opened.

    Open pages live in memory: a restart locks them all. The PIN and its wrong
    tries are stored, so a restart does not give a child five more guesses.
    """

    def __init__(
        self,
        pins: PinStore,
        hasher: PinHasher,
        now: Callable[[], float] = time.time,
        ticks: Callable[[], float] = time.monotonic,
        new_token: Callable[[], str] = lambda: secrets.token_urlsafe(32),
    ):
        self._pins = pins
        self._hasher = hasher
        self._now = now
        self._ticks = ticks
        self._new_token = new_token
        self._pages: dict[str, _OpenPage] = {}
        # Tries are counted one at a time, or many at once would all be the first.
        self._lock = threading.RLock()

    def status(self, token: str | None) -> ManagerPageStatus:
        with self._lock:
            record = self._pins.load()
            page = self._open_page(token, record)
            idle = self._ticks() - page.last_used if page else 0.0
            return ManagerPageStatus(
                pin_chosen=record is not None,
                unlocked=page is not None,
                tries_left=record.tries_left if record else TRIES,
                wait_seconds=record.seconds_to_wait(self._now()) if record else 0,
                locks_in_seconds=round(IDLE_SECONDS - idle) if page else 0,
            )

    def choose_pin(self, raw_pin: str) -> str:
        """Store the first PIN and open the page."""
        pin = choose_pin(raw_pin)
        with self._lock:
            if self._pins.load() is not None:
                raise PinAlreadyChosenError()
            record = PinRecord(pin_hash=self._hasher.hash(pin), chosen=secrets.token_hex(8))
            self._pins.save(record)
            return self._open(record)

    def unlock(self, raw_pin: str) -> str:
        """Open the page. The returned token belongs to one browser."""
        pin = read_pin(raw_pin)
        with self._lock:
            record = self._pins.load()
            if record is None:
                raise NoPinYetError()
            if record.seconds_to_wait(self._now()):
                raise PinWaitError()
            if not self._hasher.matches(pin, record.pin_hash):
                record = record.after_wrong_try(self._now())
                self._pins.save(record)
                raise PinWaitError() if record.seconds_to_wait(self._now()) else WrongPinError()
            if record.failures or record.wait_until:
                record = record.after_right_try()
                self._pins.save(record)
            return self._open(record)

    def is_unlocked(self, token: str | None) -> bool:
        """Whether this browser may use the tools. Asking does not keep it open."""
        if not token:
            return False
        with self._lock:
            return self._open_page(token, self._pins.load()) is not None

    def keep_open(self, token: str | None) -> bool:
        """Someone touched the page. Start its ten minutes again."""
        with self._lock:
            page = self._open_page(token, self._pins.load())
            if page is None:
                return False
            self._pages[_digest(token)] = replace(page, last_used=self._ticks())
            return True

    def lock(self, token: str | None) -> None:
        with self._lock:
            self._pages.pop(_digest(token), None)

    def _open(self, record: PinRecord) -> str:
        now = self._ticks()
        self._pages = {
            key: page for key, page in self._pages.items() if now - page.last_used < IDLE_SECONDS
        }
        token = self._new_token()
        self._pages[_digest(token)] = _OpenPage(record.chosen, now)
        return token

    def _open_page(self, token: str | None, record: PinRecord | None) -> _OpenPage | None:
        page = self._pages.get(_digest(token))
        if page is None or record is None or page.chosen != record.chosen:
            return None
        return page if self._ticks() - page.last_used < IDLE_SECONDS else None


def _digest(token: str | None) -> str:
    return hashlib.sha256((token or "").encode("utf-8")).hexdigest()
