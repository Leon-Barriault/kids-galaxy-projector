"""Opening, keeping and closing the manager page of the room computer."""

import itertools

import pytest

from app.application.manager_page_access import ManagerPageAccess
from app.domain.manager_page import (
    IDLE_SECONDS,
    TRIES,
    WAIT_SECONDS,
    NoPinYetError,
    PinAlreadyChosenError,
    PinFormatError,
    PinWaitError,
    WrongPinError,
)
from app.ports import PinHasher, PinStore

PIN = "204713"


class MemoryPins(PinStore):
    def __init__(self):
        self.record = None

    def load(self):
        return self.record

    def save(self, record):
        self.record = record


class ReadableHasher(PinHasher):
    def hash(self, pin):
        return f"hash of {pin}"

    def matches(self, pin, pin_hash):
        return pin_hash == f"hash of {pin}"


class Clock:
    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value


class Room:
    def __init__(self):
        count = itertools.count(1)
        self.pins = MemoryPins()
        self.now = Clock(1_800_000_000.0)
        self.ticks = Clock(50.0)
        self.access = ManagerPageAccess(
            self.pins,
            ReadableHasher(),
            now=self.now,
            ticks=self.ticks,
            new_token=lambda: f"token-{next(count)}",
        )

    def pass_time(self, seconds):
        self.now.value += seconds
        self.ticks.value += seconds


@pytest.fixture
def room():
    return Room()


def test_a_new_computer_asks_for_a_pin(room):
    status = room.access.status(None)
    assert (status.pin_chosen, status.unlocked, status.wait_seconds) == (False, False, 0)
    with pytest.raises(NoPinYetError):
        room.access.unlock(PIN)


def test_choosing_a_pin_opens_the_page_and_stores_no_digit(room):
    token = room.access.choose_pin(PIN)

    assert room.access.is_unlocked(token)
    assert room.pins.record.pin_hash == f"hash of {PIN}"
    assert room.access.status(token).pin_chosen


def test_a_pin_cannot_be_replaced_from_the_page(room):
    room.access.choose_pin(PIN)
    with pytest.raises(PinAlreadyChosenError):
        room.access.choose_pin("918273")
    assert room.access.unlock(PIN)


def test_an_unknown_or_missing_token_opens_nothing(room):
    room.access.choose_pin(PIN)
    for token in (None, "", "token-99"):
        assert not room.access.is_unlocked(token)
        assert not room.access.keep_open(token)


def test_ten_minutes_without_use_lock_the_page(room):
    token = room.access.choose_pin(PIN)

    room.pass_time(IDLE_SECONDS - 1)
    assert room.access.is_unlocked(token)
    room.pass_time(1)

    assert not room.access.is_unlocked(token)
    assert not room.access.keep_open(token)


def test_looking_is_not_using(room):
    """The page asks for news every few seconds. That must not keep it open."""
    token = room.access.choose_pin(PIN)
    for _ in range(IDLE_SECONDS // 5):
        room.access.is_unlocked(token)
        room.access.status(token)
        room.pass_time(5)
    assert not room.access.is_unlocked(token)


def test_using_the_page_keeps_it_open(room):
    token = room.access.choose_pin(PIN)
    for _ in range(4):
        room.pass_time(IDLE_SECONDS - 10)
        assert room.access.keep_open(token)
    assert room.access.status(token).locks_in_seconds == IDLE_SECONDS


def test_locking_closes_one_page_only(room):
    first = room.access.choose_pin(PIN)
    second = room.access.unlock(PIN)

    room.access.lock(first)

    assert not room.access.is_unlocked(first)
    assert room.access.is_unlocked(second)


def test_the_fifth_wrong_pin_makes_everybody_wait(room):
    room.access.choose_pin(PIN)
    for left in range(TRIES - 1, 0, -1):
        with pytest.raises(WrongPinError):
            room.access.unlock("918273")
        assert room.access.status(None).tries_left == left
    with pytest.raises(PinWaitError):
        room.access.unlock("918273")

    # The right PIN has to wait too, or a child could keep guessing.
    with pytest.raises(PinWaitError):
        room.access.unlock(PIN)
    assert room.access.status(None).wait_seconds == WAIT_SECONDS

    room.pass_time(WAIT_SECONDS)
    assert room.access.unlock(PIN)


def test_the_wait_is_stored_so_a_restart_does_not_end_it(room):
    room.access.choose_pin(PIN)
    for _ in range(TRIES):
        with pytest.raises((WrongPinError, PinWaitError)):
            room.access.unlock("918273")

    restarted = ManagerPageAccess(room.pins, ReadableHasher(), now=room.now, ticks=room.ticks)

    with pytest.raises(PinWaitError):
        restarted.unlock(PIN)


def test_a_half_typed_pin_is_not_a_wrong_try(room):
    room.access.choose_pin(PIN)
    for _ in range(TRIES + 1):
        with pytest.raises(PinFormatError):
            room.access.unlock("2047")
    assert room.access.status(None).tries_left == TRIES


def test_forgetting_the_pin_closes_the_pages_that_used_it(room):
    """The reset command removes the stored PIN while the server is running."""
    token = room.access.choose_pin(PIN)
    room.pins.record = None

    assert not room.access.is_unlocked(token)
    assert not room.access.status(token).pin_chosen

    room.access.choose_pin("918273")
    assert not room.access.is_unlocked(token)
