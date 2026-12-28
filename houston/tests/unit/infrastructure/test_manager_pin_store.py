"""Where the PIN of the manager page is kept."""

import os
import stat

import pytest

from app.domain.manager_page import PinRecord
from app.infrastructure.manager_pin_store import JsonPinStore, ScryptPinHasher

RECORD = PinRecord(pin_hash="scrypt$abc", chosen="1f", failures=2, wait_until=1_800_000_300.0)


def test_a_stored_pin_survives_a_restart(tmp_path):
    JsonPinStore(tmp_path).save(RECORD)
    assert JsonPinStore(tmp_path).load() == RECORD


def test_a_room_without_a_pin_has_no_record(tmp_path):
    assert JsonPinStore(tmp_path).load() is None


def test_only_the_owner_can_read_the_file(tmp_path):
    JsonPinStore(tmp_path).save(RECORD)
    files = list(tmp_path.iterdir())
    assert [path.name for path in files] == ["manager-page.json"]
    if os.name != "nt":
        assert stat.S_IMODE(files[0].stat().st_mode) == 0o600


@pytest.mark.parametrize("content", ["", "{", "null", "[]", '{"pin_hash": 5}', '{"failures": "x"}'])
def test_a_damaged_file_opens_nothing(tmp_path, content):
    """A power cut can damage it. The page must then stay shut, not ask for a new PIN."""
    (tmp_path / "manager-page.json").write_text(content, encoding="utf-8")

    record = JsonPinStore(tmp_path).load()

    assert record is not None
    assert not ScryptPinHasher().matches("204713", record.pin_hash)
    assert not ScryptPinHasher().matches("", record.pin_hash)


def test_the_hash_hides_the_pin_and_differs_each_time():
    hasher = ScryptPinHasher()
    first, second = hasher.hash("204713"), hasher.hash("204713")

    assert "204713" not in first
    assert first != second
    assert hasher.matches("204713", first)
    assert hasher.matches("204713", second)
    assert not hasher.matches("204714", first)
