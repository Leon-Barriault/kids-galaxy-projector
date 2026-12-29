"""The Wi-Fi password is a secret of the room."""

import os
import stat

import pytest

from app.domain.room_wifi import RoomWifi
from app.infrastructure.wifi_store import FILE_NAME, JsonWifiStore

WIFI = RoomWifi("KidsGalaxy", "planets4ever")


def test_it_is_remembered_after_a_restart_and_can_be_forgotten(tmp_path):
    store = JsonWifiStore(tmp_path / "state")
    assert store.load() is None
    store.save(WIFI)
    assert JsonWifiStore(tmp_path / "state").load() == WIFI
    store.save(None)
    store.save(None)
    assert store.load() is None


@pytest.mark.skipif(os.name == "nt", reason="Windows protects the whole folder instead")
def test_only_the_owner_can_read_it(tmp_path):
    JsonWifiStore(tmp_path).save(WIFI)
    assert stat.S_IMODE((tmp_path / FILE_NAME).stat().st_mode) == 0o600
    assert [path.name for path in tmp_path.iterdir()] == [FILE_NAME]


@pytest.mark.parametrize("damage", ["", "[]", '{"name": "Room"}', '{"name": "R", "password": "1"}'])
def test_a_damaged_file_means_typing_it_again(tmp_path, damage):
    (tmp_path / FILE_NAME).write_text(damage, encoding="utf-8")
    assert JsonWifiStore(tmp_path).load() is None
