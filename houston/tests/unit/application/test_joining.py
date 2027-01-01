"""A tablet without a code: one number on two screens, and an adult who says yes."""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest

from app.application.enrollment_use_cases import EnrollmentUseCases
from app.application.joining import Joining
from app.domain.enrollment import TabletRole
from app.domain.enrollment_errors import ManagerAlreadyLinkedError
from app.domain.joining import (
    JoinBusyError,
    JoinClosedError,
    JoinInvalidError,
    JoinState,
    JoinUnknownError,
    join_number,
)
from app.infrastructure.enrollment_store import JsonEnrollmentStore
from tests.unit.application.test_enrollment_use_cases import CSR, FakeSigner

WORD = "0f" * 16
PROMISE = hashlib.sha256(WORD.encode()).hexdigest()


class Clock:
    def __init__(self):
        self.now = datetime(2027, 1, 4, 9, tzinfo=UTC)

    def __call__(self):
        return self.now

    def pass_by(self, seconds):
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def enrollment(tmp_path):
    return EnrollmentUseCases(JsonEnrollmentStore(tmp_path), FakeSigner())


@pytest.fixture
def joining(enrollment, clock):
    return Joining(enrollment, clock=clock)


def ask(joining, role="kid"):
    joining.watch(role)
    request = joining.ask(role, CSR, PROMISE)
    return joining.answer(request.request_id, WORD)


def test_both_sides_see_the_same_number_and_the_tablet_gets_its_card(joining, enrollment):
    asked = ask(joining)
    [seen] = joining.watch("kid")
    expected = join_number(
        role=TabletRole.KID,
        fingerprint="ab" * 32,
        csr=CSR,
        tablet_word=WORD,
        room_word=asked.room_word,
    )
    assert seen.number == expected
    assert len(expected) == 6
    joining.allow(asked.request_id)
    answer = joining.answer(asked.request_id, WORD)
    assert answer.state is JoinState.ALLOWED
    assert answer.card["role"] == "kid"
    assert enrollment.kid_already_linked()
    assert joining.watch("kid") == []


def test_the_apps_do_the_same_sum():
    """The same example stands in JoinNumberTest.kt."""
    number = join_number(
        role=TabletRole.KID,
        fingerprint="AB" * 32,
        csr="-----BEGIN CERTIFICATE REQUEST-----\nabc\n-----END CERTIFICATE REQUEST-----\n",
        tablet_word="00112233445566778899aabbccddeeff",
        room_word="ffeeddccbbaa99887766554433221100",
    )
    assert number == "648572"


@pytest.mark.parametrize("change", ["fingerprint", "csr", "tablet_word", "room_word", "role"])
def test_somebody_in_between_changes_the_number(change):
    facts = {
        "role": TabletRole.KID,
        "fingerprint": "ab" * 32,
        "csr": CSR,
        "tablet_word": WORD,
        "room_word": "1e" * 16,
    }
    other = TabletRole.MANAGER if change == "role" else "cd" * 16
    assert join_number(**facts) != join_number(**{**facts, change: other})


def test_nobody_can_ask_while_the_page_is_closed(joining, clock):
    with pytest.raises(JoinClosedError):
        joining.ask("kid", CSR, PROMISE)
    joining.watch("kid")
    with pytest.raises(JoinClosedError):
        joining.ask("manager", CSR, PROMISE)
    clock.pass_by(15)
    with pytest.raises(JoinClosedError):
        joining.ask("kid", CSR, PROMISE)


def test_a_question_goes_when_the_page_is_left(joining, clock):
    asked = ask(joining)
    clock.pass_by(16)
    joining.watch("kid")
    with pytest.raises(JoinUnknownError):
        joining.allow(asked.request_id)


def test_two_adults_can_add_two_kinds_at_once(joining, clock):
    asked = ask(joining, "kid")
    clock.pass_by(10)
    joining.watch("manager")
    assert [item.request_id for item in joining.watch("kid")] == [asked.request_id]
    clock.pass_by(10)
    joining.watch("manager")
    clock.pass_by(10)
    with pytest.raises(JoinClosedError):
        joining.ask("kid", CSR, PROMISE)


def test_an_allowed_tablet_gets_its_card_after_the_page_is_left(joining, clock):
    asked = ask(joining)
    joining.allow(asked.request_id)
    clock.pass_by(60)
    assert joining.answer(asked.request_id, WORD).card is not None


def test_the_room_says_its_word_before_the_tablet_shows_its_own(joining):
    joining.watch("kid")
    request = joining.ask("kid", CSR, PROMISE)
    assert joining.watch("kid") == [], "no number before both words are known"
    with pytest.raises(JoinUnknownError):
        joining.answer(request.request_id, "aa" * 16)
    with pytest.raises(JoinUnknownError):
        joining.allow(request.request_id)


def test_no_means_no_card(joining, enrollment):
    asked = ask(joining)
    joining.refuse(asked.request_id)
    assert joining.answer(asked.request_id, WORD).state is JoinState.REFUSED
    with pytest.raises(JoinUnknownError):
        joining.allow(asked.request_id)
    assert not enrollment.kid_already_linked()


def test_a_second_press_makes_no_second_card(joining, enrollment):
    asked = ask(joining)
    joining.allow(asked.request_id)
    with pytest.raises(JoinUnknownError):
        joining.allow(asked.request_id)
    assert len(enrollment.list_tablets()["tablets"]) == 1


def test_a_crowd_is_stopped(joining):
    for _ in range(4):
        ask(joining)
    with pytest.raises(JoinBusyError):
        ask(joining)


def test_the_setup_page_adds_the_first_manager_only(joining, enrollment):
    enrollment.unlock_setup()
    joining.allow(ask(joining, "manager").request_id, first_setup=True)
    second = ask(joining, "manager")
    with pytest.raises(ManagerAlreadyLinkedError):
        joining.allow(second.request_id, first_setup=True)
    assert [item.request_id for item in joining.watch("manager")] == [second.request_id]


@pytest.mark.parametrize(
    ("role", "csr", "promise"),
    [("projector", CSR, PROMISE), ("kid", "é" * 40, PROMISE), ("kid", CSR, "X" * 64)],
)
def test_nonsense_is_refused(joining, role, csr, promise):
    joining.watch("kid")
    with pytest.raises(JoinInvalidError):
        joining.ask(role, csr, promise)
