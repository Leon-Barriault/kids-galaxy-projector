"""The PIN of the manager page: what is accepted, and what a wrong one costs."""

import pytest

from app.domain.manager_page import (
    TRIES,
    WAIT_SECONDS,
    PinFormatError,
    PinRecord,
    PinTooEasyError,
    choose_pin,
    read_pin,
)

NOW = 1_800_000_000.0


@pytest.mark.parametrize("raw", ["", "12345", "1234567", "12345a", " 123456", "12 456", "١٢٣٤٥٦"])
def test_a_pin_is_six_digits_and_nothing_else(raw):
    with pytest.raises(PinFormatError):
        read_pin(raw)


def test_a_pin_keeps_its_leading_zeros():
    assert read_pin("004271") == "004271"


@pytest.mark.parametrize("raw", ["000000", "777777", "123456", "654321", "012345", "987654"])
def test_the_first_guesses_of_a_child_cannot_be_chosen(raw):
    with pytest.raises(PinTooEasyError):
        choose_pin(raw)
    # Typing one of them later is a wrong try like any other.
    assert read_pin(raw) == raw


def test_an_ordinary_pin_can_be_chosen():
    assert choose_pin("204713") == "204713"


def test_five_wrong_tries_start_a_wait():
    record = PinRecord(pin_hash="s", chosen="c")
    for used in range(1, TRIES):
        record = record.after_wrong_try(NOW)
        assert record.tries_left == TRIES - used
        assert record.seconds_to_wait(NOW) == 0

    record = record.after_wrong_try(NOW)

    assert record.seconds_to_wait(NOW) == WAIT_SECONDS
    assert record.seconds_to_wait(NOW + WAIT_SECONDS - 0.5) == 1
    assert record.seconds_to_wait(NOW + WAIT_SECONDS) == 0
    # The next round starts with all its tries.
    assert record.tries_left == TRIES


def test_a_right_pin_forgives_the_wrong_ones():
    record = PinRecord(pin_hash="s", chosen="c").after_wrong_try(NOW).after_right_try()
    assert record == PinRecord(pin_hash="s", chosen="c")


def test_a_corrected_clock_does_not_turn_five_minutes_into_a_year():
    record = PinRecord(pin_hash="s", chosen="c", wait_until=NOW)
    assert record.seconds_to_wait(NOW - 86_400 * 365) == 0
