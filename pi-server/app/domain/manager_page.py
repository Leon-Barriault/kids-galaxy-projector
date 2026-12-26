"""Rules for the manager page on the room computer.

The PIN keeps a child at the keyboard away from the tools. It is not a wall
against the adult who owns the computer: that person can make it forget the PIN.
"""

import re
from dataclasses import dataclass, replace
from itertools import pairwise
from math import ceil

from app.domain.errors import DomainError, RateLimitedError, ValidationError

PIN = re.compile(r"[0-9]{6}")
TRIES = 5
WAIT_SECONDS = 5 * 60
IDLE_SECONDS = 10 * 60


class PinFormatError(ValidationError):
    default_message_key = "manager_pin_format"
    error_code = "pin_format"


class PinTooEasyError(ValidationError):
    default_message_key = "manager_pin_easy"
    error_code = "pin_easy"


class NoPinYetError(DomainError):
    default_message_key = "manager_pin_missing"
    error_code = "pin_missing"


class PinAlreadyChosenError(DomainError):
    default_message_key = "manager_pin_chosen"
    error_code = "pin_chosen"


class WrongPinError(DomainError):
    default_message_key = "manager_pin_wrong"
    error_code = "pin_wrong"


class PinWaitError(RateLimitedError):
    default_message_key = "manager_pin_wait"
    error_code = "pin_wait"


def read_pin(raw: str) -> str:
    """Six digits, exactly as typed."""
    if not PIN.fullmatch(raw):
        raise PinFormatError()
    return raw


def choose_pin(raw: str) -> str:
    """A new PIN. The ones a child tries first are refused: 111111, 123456."""
    pin = read_pin(raw)
    steps = {int(after) - int(before) for before, after in pairwise(pin)}
    if steps in ({0}, {1}, {-1}):
        raise PinTooEasyError()
    return pin


@dataclass(frozen=True)
class PinRecord:
    """The stored PIN and what wrong tries have cost so far."""

    #: What the hasher made of the PIN. Never the PIN.
    pin_hash: str
    #: New each time a PIN is chosen, so pages opened with an older one close.
    chosen: str
    failures: int = 0
    wait_until: float = 0.0

    @property
    def tries_left(self) -> int:
        return TRIES - self.failures

    def seconds_to_wait(self, now: float) -> int:
        left = self.wait_until - now
        # A longer wait than we ever ask for means the clock was corrected.
        return ceil(left) if 0 < left <= WAIT_SECONDS else 0

    def after_wrong_try(self, now: float) -> "PinRecord":
        if self.failures + 1 < TRIES:
            return replace(self, failures=self.failures + 1)
        return replace(self, failures=0, wait_until=now + WAIT_SECONDS)

    def after_right_try(self) -> "PinRecord":
        return replace(self, failures=0, wait_until=0.0)
