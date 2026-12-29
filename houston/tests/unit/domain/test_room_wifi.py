"""The code that a phone scans to join the Wi-Fi."""

import pytest

from app.domain.errors import ValidationError
from app.domain.room_wifi import RoomWifi


def test_the_code_a_phone_understands():
    assert (
        RoomWifi("KidsGalaxy", "planets4ever").code() == "WIFI:T:WPA;S:KidsGalaxy;P:planets4ever;;"
    )


def test_signs_with_a_meaning_are_escaped():
    wifi = RoomWifi('Mia, Léo; "Salle: 2"', r"a;b\c,d:e")
    assert wifi.code() == r"WIFI:T:WPA;S:Mia\, Léo\; \"Salle\: 2\";P:a\;b\\c\,d\:e;;"


def test_an_open_wifi_has_no_password():
    assert RoomWifi("Library", "").code() == "WIFI:T:nopass;S:Library;;"


@pytest.mark.parametrize(
    ("name", "password"),
    [
        ("", "planets4ever"),
        ("   ", "planets4ever"),
        ("é" * 17, "planets4ever"),  # 34 bytes. Wi-Fi allows 32.
        ("Room\n2", "planets4ever"),
        ("KidsGalaxy", "short"),
        ("KidsGalaxy", "x" * 65),
        ("KidsGalaxy", "g" * 64),  # 64 signs are only right for a key in hexadecimal.
        ("KidsGalaxy", "tab\there!"),
        ("KidsGalaxy", "été à la mer"),
    ],
)
def test_a_wifi_that_cannot_exist_is_refused(name, password):
    with pytest.raises(ValidationError):
        RoomWifi(name, password)


def test_the_limits_themselves_are_accepted():
    RoomWifi("é" * 16, "x" * 8)
    RoomWifi("KidsGalaxy", "x" * 63)
    RoomWifi("KidsGalaxy", "0123456789abcdefABCDEF0123456789" * 2)
