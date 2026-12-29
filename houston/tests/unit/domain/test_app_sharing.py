"""Which app file may leave this computer, and for how long."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.domain.app_sharing import (
    LINK_LIFETIME,
    AppFile,
    AppProblem,
    DownloadLink,
    best_file,
    download_name,
    new_link_code,
)
from app.domain.enrollment import TabletRole

NOW = datetime(2026, 12, 29, 9, 0, tzinfo=UTC)


def app_file(**changes) -> AppFile:
    facts = {
        "path": Path("kids-galaxy.apk"),
        "package": "com.kidsgalaxy",
        "version_name": "1.2.0",
        "version_code": 3,
        "size": 14_000_000,
        "changed_at": 100.0,
        "is_signed": True,
        "is_test_build": False,
        "holds_card": False,
    }
    return AppFile(**{**facts, **changes})


def test_a_signed_app_without_a_card_may_be_shared():
    assert app_file().problem() is None


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"holds_card": True}, AppProblem.HOLDS_CARD),
        ({"is_signed": False}, AppProblem.NOT_SIGNED),
        ({"is_test_build": True}, AppProblem.TEST_BUILD),
        ({"is_test_build": True, "holds_card": True}, AppProblem.HOLDS_CARD),
    ],
)
def test_other_files_say_why_they_stay_here(changes, problem):
    assert app_file(**changes).problem() is problem


def test_the_bench_shares_its_own_test_build_but_never_a_card():
    assert app_file(is_test_build=True).problem(on_the_bench=True) is None
    assert (
        app_file(is_test_build=True, holds_card=True).problem(on_the_bench=True)
        is AppProblem.HOLDS_CARD
    )


def test_each_role_gets_its_own_app():
    kid = app_file()
    manager = app_file(package="com.kidsgalaxy.manager")
    stranger = app_file(package="com.example.game", version_code=99)
    files = (stranger, manager, kid)
    assert best_file(files, TabletRole.KID) is kid
    assert best_file(files, TabletRole.MANAGER) is manager
    assert best_file((stranger,), TabletRole.KID) is None


def test_the_newest_version_is_chosen_and_then_the_newest_file():
    old = app_file(version_code=2, changed_at=900.0)
    first = app_file(version_code=3, changed_at=100.0)
    again = app_file(version_code=3, changed_at=200.0)
    assert best_file((old, first, again), TabletRole.KID) is again


def test_a_file_that_can_be_shared_wins_over_a_newer_one_that_cannot():
    good = app_file(version_code=3)
    with_card = app_file(version_code=4, holds_card=True)
    assert best_file((with_card, good), TabletRole.KID) is good
    assert best_file((with_card,), TabletRole.KID) is with_card


def test_the_name_on_the_phone_never_comes_from_the_folder():
    assert download_name(TabletRole.KID) == "kids-galaxy.apk"
    assert download_name(TabletRole.MANAGER) == "kids-galaxy-manager.apk"


def test_a_link_closes_after_ten_minutes():
    link = DownloadLink(
        code_hash="x", role=TabletRole.KID, app=app_file(), closes_at=NOW + LINK_LIFETIME
    )
    assert timedelta(minutes=10) == LINK_LIFETIME
    assert link.is_open(NOW)
    assert link.is_open(NOW + LINK_LIFETIME - timedelta(seconds=1))
    assert not link.is_open(NOW + LINK_LIFETIME)


def test_a_code_cannot_be_guessed():
    codes = {new_link_code() for _ in range(200)}
    assert len(codes) == 200
    # 16 random bytes: 128 bits, in letters that a web address may hold.
    assert all(
        len(code) == 22 and code.replace("-", "").replace("_", "").isalnum() for code in codes
    )
