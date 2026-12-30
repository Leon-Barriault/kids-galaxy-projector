from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.config import Settings
from app.factory import create_app


def app_settings(tmp_path, **overrides):
    values = {
        "upload_dir": tmp_path / "uploads",
        "state_dir": tmp_path / "state",
        "static_dir": tmp_path / "static",
        "rate_limit_seconds": 0.0,
        "authorization_enabled": False,
    }
    values.update(overrides)
    return Settings(**values)


def manager_headers():
    return {
        "X-Kids-Galaxy-Proxy": PROXY_MARKER,
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "manager",
    }


def kid_headers():
    return {
        "X-Kids-Galaxy-Proxy": PROXY_MARKER,
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Role": "kid",
    }


def test_default_behavior_is_auto_and_safe(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    body = client.get("/api/behavior").json()

    assert body["settings"] == {
        "mode": "auto",
        "manual_theme": "default",
        "region": "ca-qc",
        "planet_speed": 1.0,
        "ambient_effects": True,
        "projector_language": "en",
        "asteroid_belt_enabled": False,
        "comets_enabled": False,
        "comet_frequency": "normal",
        "flyby_asteroids_enabled": False,
        "flyby_frequency": "normal",
        "planet_rendering": "front-view",
        "calm_mode": True,
        "clean_wall": False,
        "planet_visits": True,
        "newest_name_seconds": 30,
        "enabled_themes": [
            "default",
            "halloween",
            "easter",
            "christmas",
            "remembrance-day",
            "canada-day",
            "fete-nationale",
            "thanksgiving",
            "new-year",
            "family-day",
            "valentine",
            "saint-patrick",
            "birthday",
            "night-sky",
        ],
        "today_only": None,
    }
    assert body["effective"]["mode"] == "auto"
    assert body["effective"]["planet_speed"] == 0.25
    assert body["effective"]["calm_mode"] is True
    assert body["effective"]["clean_wall"] is False
    assert body["effective"]["projector_language"] == "en"
    assert body["effective"]["asteroid_belt_enabled"] is False
    assert body["effective"]["comets_enabled"] is False
    assert body["effective"]["flyby_asteroids_enabled"] is False
    assert body["effective"]["planet_rendering"] == "front-view"
    assert body["effective"]["planet_visits"] is True
    assert body["effective"]["newest_name_seconds"] == 30
    assert body["effective"]["wall_words"] == ""


def test_manager_can_configure_theme_region_motion_language_and_space_activity(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put(
        "/api/behavior",
        json={
            "mode": "manual",
            "manual_theme": "halloween",
            "region": "ca-on",
            "planet_speed": 1.5,
            "calm_mode": False,
            "ambient_effects": False,
            "projector_language": "fr",
            "asteroid_belt_enabled": True,
            "comets_enabled": True,
            "comet_frequency": "frequent",
            "flyby_asteroids_enabled": True,
            "flyby_frequency": "rare",
            "planet_rendering": "front-view",
            "planet_visits": False,
            "newest_name_seconds": 300,
            "enabled_themes": ["default", "halloween", "easter"],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["settings"]["region"] == "ca-on"
    assert body["settings"]["planet_rendering"] == "front-view"
    assert body["effective"] == {
        "theme": "halloween",
        "planet_speed": 1.5,
        "ambient_effects": False,
        "mode": "manual",
        "projector_language": "fr",
        "asteroid_belt_enabled": True,
        "comets_enabled": True,
        "comet_frequency": "frequent",
        "flyby_asteroids_enabled": True,
        "flyby_frequency": "rare",
        "planet_rendering": "front-view",
        "calm_mode": False,
        "clean_wall": False,
        "planet_visits": False,
        "newest_name_seconds": 300,
        "wall_words": "",
    }


def test_manager_can_select_every_new_theme_manually(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    for theme in (
        "remembrance-day",
        "canada-day",
        "fete-nationale",
        "thanksgiving",
        "new-year",
        "family-day",
        "valentine",
        "saint-patrick",
        "birthday",
        "night-sky",
    ):
        response = client.put(
            "/api/behavior",
            json={
                "mode": "manual",
                "manual_theme": theme,
                "enabled_themes": ["default", theme],
            },
        )
        assert response.status_code == 200
        assert response.json()["effective"]["theme"] == theme


def test_behavior_settings_survive_app_recreation(tmp_path):
    settings = app_settings(tmp_path)
    first = TestClient(create_app(settings))
    first.put(
        "/api/behavior",
        json={
            "mode": "manual",
            "manual_theme": "christmas",
            "region": "ca-bc",
            "planet_speed": 0.75,
            "ambient_effects": True,
            "projector_language": "fr",
            "asteroid_belt_enabled": True,
            "comets_enabled": True,
            "comet_frequency": "rare",
            "flyby_asteroids_enabled": True,
            "flyby_frequency": "frequent",
            "enabled_themes": ["default", "christmas"],
            "today_only": None,
        },
    )

    second = TestClient(create_app(settings))
    body = second.get("/api/behavior").json()

    assert body["settings"]["manual_theme"] == "christmas"
    assert body["settings"]["region"] == "ca-bc"
    assert body["settings"]["projector_language"] == "fr"
    assert body["settings"]["asteroid_belt_enabled"] is True
    assert body["settings"]["comets_enabled"] is True
    assert body["settings"]["flyby_asteroids_enabled"] is True
    assert body["settings"]["enabled_themes"] == ["default", "christmas"]
    assert body["effective"]["theme"] == "christmas"
    assert body["effective"]["planet_speed"] == 0.25
    assert body["effective"]["projector_language"] == "fr"


def test_a_sky_chosen_by_hand_is_shown_although_the_calendar_skips_it(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put(
        "/api/behavior",
        json={
            "mode": "manual",
            "manual_theme": "christmas",
            "enabled_themes": ["default", "halloween"],
        },
    )

    assert response.status_code == 200
    assert response.json()["effective"]["theme"] == "christmas"


def test_unknown_region_is_rejected_by_http_contract(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put("/api/behavior", json={"region": "ca-made-up"})

    assert response.status_code == 422


def test_out_of_range_planet_speed_is_rejected_by_http_contract(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put(
        "/api/behavior",
        json={"mode": "manual", "manual_theme": "default", "planet_speed": 9},
    )

    assert response.status_code == 422


def test_unknown_projector_language_is_rejected_by_http_contract(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put(
        "/api/behavior",
        json={"projector_language": "es"},
    )

    assert response.status_code == 422


def test_unknown_event_frequency_is_rejected_by_http_contract(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put(
        "/api/behavior",
        json={"comets_enabled": True, "comet_frequency": "constant"},
    )

    assert response.status_code == 422


def test_secure_mode_requires_manager_to_update_behavior(tmp_path):
    settings = app_settings(
        tmp_path,
        authorization_enabled=True,
        trusted_role_proxy_hosts=("testclient",),
    )
    client = TestClient(create_app(settings))
    payload = {
        "mode": "manual",
        "manual_theme": "easter",
        "region": "ca-qc",
        "planet_speed": 1.0,
        "ambient_effects": True,
        "projector_language": "fr",
        "asteroid_belt_enabled": True,
        "comets_enabled": True,
        "flyby_asteroids_enabled": True,
    }

    assert client.put("/api/behavior", json=payload, headers=kid_headers()).status_code == 403
    assert client.put("/api/behavior", json=payload, headers=manager_headers()).status_code == 200


@pytest.mark.parametrize("chosen", ["classic", "front-view"])
def test_older_manager_builds_that_omit_planet_rendering_leave_it_alone(tmp_path, chosen):
    client = TestClient(create_app(app_settings(tmp_path)))
    client.put("/api/behavior", json={"planet_rendering": chosen})

    body = client.put("/api/behavior", json={"mode": "auto"}).json()

    assert body["settings"]["planet_rendering"] == chosen
    assert body["effective"]["planet_rendering"] == chosen


@pytest.mark.parametrize("chosen", [True, False])
def test_older_manager_builds_that_omit_planet_visits_leave_them_alone(tmp_path, chosen):
    client = TestClient(create_app(app_settings(tmp_path)))
    client.put("/api/behavior", json={"planet_visits": chosen})

    body = client.put("/api/behavior", json={"mode": "auto"}).json()

    assert body["settings"]["planet_visits"] is chosen
    assert body["effective"]["planet_visits"] is chosen


@pytest.mark.parametrize("chosen", [0, 60])
def test_older_manager_builds_that_omit_the_name_delay_leave_it_alone(tmp_path, chosen):
    client = TestClient(create_app(app_settings(tmp_path)))
    client.put("/api/behavior", json={"newest_name_seconds": chosen})

    body = client.put("/api/behavior", json={"mode": "auto"}).json()

    assert body["settings"]["newest_name_seconds"] == chosen
    assert body["effective"]["newest_name_seconds"] == chosen


@pytest.mark.parametrize("seconds", [-1, 3601, "soon"])
def test_a_name_delay_that_makes_no_sense_is_refused(tmp_path, seconds):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put("/api/behavior", json={"newest_name_seconds": seconds})

    assert response.status_code == 422
    assert client.get("/api/behavior").json()["settings"]["newest_name_seconds"] == 30


def test_manager_can_enable_calm_mode_and_clean_wall(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    body = client.put(
        "/api/behavior",
        json={"mode": "auto", "planet_speed": 1.5, "calm_mode": True, "clean_wall": True},
    ).json()

    assert body["settings"]["calm_mode"] is True
    assert body["settings"]["clean_wall"] is True
    assert body["effective"]["calm_mode"] is True
    assert body["effective"]["clean_wall"] is True
    assert body["effective"]["planet_speed"] == 0.25


def test_unknown_planet_rendering_is_rejected_by_http_contract(tmp_path):
    client = TestClient(create_app(app_settings(tmp_path)))

    response = client.put("/api/behavior", json={"planet_rendering": "hologram"})

    assert response.status_code == 422


class Room:
    """A room whose day the test decides."""

    def __init__(self, tmp_path, monkeypatch, day: date):
        self.day = day
        monkeypatch.setattr("app.factory.SystemClock", lambda **_: self)
        self.client = TestClient(create_app(app_settings(tmp_path)))

    def today(self) -> date:
        return self.day

    def look(self) -> dict:
        return self.client.get("/api/behavior").json()

    def change(self, **settings):
        """What a page does: it sends every setting back, with what was pressed."""
        return self.client.put("/api/behavior", json={**self.look()["settings"], **settings})


def test_the_answer_has_the_dates_of_the_holidays(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2026, 12, 24))

    calendar = room.look()["calendar"]

    assert calendar["today"] == "2026-12-24"
    assert calendar["now"] == {
        "theme": "christmas",
        "from": "2026-12-01",
        "day": "2026-12-25",
        "until": "2026-12-26",
    }
    assert calendar["next"] == {
        "theme": "new-year",
        "from": "2026-12-27",
        "day": "2027-01-01",
        "until": "2027-01-06",
    }
    themes = [holiday["theme"] for holiday in calendar["holidays"]]
    assert themes[:3] == ["christmas", "new-year", "valentine"]
    assert "birthday" not in themes
    assert "family-day" not in themes


def test_the_dates_follow_the_province_and_what_is_skipped(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2027, 2, 1))
    without = [theme for theme in room.look()["settings"]["enabled_themes"] if theme != "valentine"]

    calendar = room.change(region="ca-on", enabled_themes=without).json()["calendar"]

    assert calendar["now"] is None
    assert (calendar["next"]["theme"], calendar["next"]["from"]) == ("family-day", "2027-02-11")


def test_one_sky_for_one_day(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2027, 5, 4))

    body = room.change(today_only={"theme": "birthday", "words": " Bonne fête, Léa ! "}).json()

    assert body["effective"]["theme"] == "birthday"
    assert body["effective"]["wall_words"] == "Bonne fête, Léa\u00a0!"
    assert body["settings"]["today_only"] == {
        "theme": "birthday",
        "words": "Bonne fête, Léa\u00a0!",
        "day": "2027-05-04",
    }
    assert room.look() == body

    room.day = date(2027, 5, 5)
    after_midnight = room.look()
    assert after_midnight["effective"]["theme"] == "default"
    assert after_midnight["effective"]["wall_words"] == ""
    assert after_midnight["settings"]["today_only"] is None
    assert "Léa" not in (tmp_path / "state" / "galaxy_behavior.json").read_text(encoding="utf-8")


def test_a_page_that_stayed_open_does_not_bring_yesterday_back(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2027, 5, 4))
    of_yesterday = room.change(today_only={"theme": "birthday", "words": "Léa"}).json()["settings"]

    room.day = date(2027, 5, 5)
    body = room.client.put("/api/behavior", json={**of_yesterday, "calm_mode": False}).json()

    assert body["settings"]["today_only"] is None
    assert body["effective"]["theme"] == "default"


def test_the_calendar_has_the_wall_again_when_the_manager_says_so(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2026, 12, 24))
    room.change(today_only={"theme": "birthday", "words": "Léa"})

    body = room.change(today_only=None).json()

    assert body["effective"]["theme"] == "christmas"


@pytest.mark.parametrize(
    "wrong",
    [
        {"theme": "birthday", "words": "x" * 41},
        {"theme": "party", "words": ""},
        {"words": "Léa"},
        "birthday",
    ],
)
def test_a_sky_for_one_day_that_makes_no_sense_is_refused(tmp_path, monkeypatch, wrong):
    room = Room(tmp_path, monkeypatch, date(2027, 5, 4))

    assert room.change(today_only=wrong).status_code == 422


def test_a_manager_tablet_from_before_leaves_the_sky_for_one_day_alone(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2027, 5, 4))
    settings = room.change(today_only={"theme": "birthday", "words": "Léa"}).json()["settings"]
    del settings["today_only"]

    body = room.client.put("/api/behavior", json={**settings, "calm_mode": False}).json()

    assert body["settings"]["calm_mode"] is False
    assert body["settings"]["today_only"]["words"] == "Léa"


@pytest.mark.parametrize("valentine_is_on", [True, False])
def test_a_manager_tablet_from_before_cannot_skip_a_holiday_it_does_not_know(
    tmp_path, monkeypatch, valentine_is_on
):
    room = Room(tmp_path, monkeypatch, date(2027, 2, 14))
    enabled = room.look()["settings"]["enabled_themes"]
    if not valentine_is_on:
        enabled = [theme for theme in enabled if theme != "valentine"]
    settings = room.change(enabled_themes=enabled).json()["settings"]
    # It keeps the holidays it knows, and skips Halloween.
    of_the_tablet = [
        theme
        for theme in settings["enabled_themes"]
        if theme not in ("valentine", "saint-patrick", "birthday", "halloween")
    ]
    del settings["today_only"]

    body = room.client.put(
        "/api/behavior", json={**settings, "enabled_themes": of_the_tablet}
    ).json()

    assert body["effective"]["theme"] == ("valentine" if valentine_is_on else "default")
    assert "saint-patrick" in body["settings"]["enabled_themes"]
    assert "halloween" not in body["settings"]["enabled_themes"]


def test_removing_the_names_takes_the_words_too(tmp_path, monkeypatch):
    room = Room(tmp_path, monkeypatch, date(2027, 5, 4))
    room.change(today_only={"theme": "birthday", "words": "Bonne fête, Léa !"})

    assert room.client.post("/api/planets/clear-names").status_code == 200

    body = room.look()
    assert body["effective"]["theme"] == "birthday"
    assert body["effective"]["wall_words"] == ""
