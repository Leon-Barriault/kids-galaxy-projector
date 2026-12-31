"""End-to-end contract for kid-tablet vector drawing sidecars."""

import io
import json
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.factory import create_app


def _png() -> bytes:
    image = Image.new("RGB", (128, 128), (255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _manifest(background: str = "#ffffff", *, duplicate_ids: bool = False) -> bytes:
    second_id = "purple-top" if duplicate_ids else "green-meridian"
    return json.dumps(
        {
            "version": 1,
            "coordinate_space": "normalized-canvas-v1",
            "canvas": {"width": 128, "height": 128},
            "background_color": background,
            "background_explicit": True,
            "strokes": [
                {
                    "stroke_id": "purple-top",
                    "order": 0,
                    "color": "#7b1fa2",
                    "width_px": 18,
                    "width_normalized": 0.140625,
                    "points": [[0.08, 0.12], [0.5, 0.1], [0.92, 0.14]],
                },
                {
                    "stroke_id": second_id,
                    "order": 1,
                    "color": "#43a047",
                    "width_px": 14,
                    "width_normalized": 0.109375,
                    "points": [[0.48, 0.25], [0.52, 0.55], [0.5, 0.92]],
                },
            ],
            "raster": {
                "background_fill": "solid",
                "stroke_cap": "round",
                "stroke_join": "round",
                "stroke_order": "oldest-to-newest",
            },
        }
    ).encode()


def test_manifest_is_required_for_every_new_planet(raw_client: TestClient):
    response = raw_client.post(
        "/api/upload",
        files={"file": ("planet.png", _png(), "image/png")},
        data={"name": "Image Only"},
    )
    assert response.status_code == 422
    assert any(error.get("loc", [])[-1:] == ["manifest"] for error in response.json()["detail"])


def send_planet(client: TestClient, headers: dict | None = None, **changes: str):
    return client.post(
        "/api/upload",
        files={
            "file": ("planet.png", _png(), "image/png"),
            "manifest": ("drawing-manifest.json", _manifest(), "application/json"),
        },
        data={"name": "Manifest Planet", "body_color": "#ffffff", **changes},
        headers=headers,
    )


@pytest.fixture
def busy_room(settings):
    """A room with its usual cooldown between two launches."""
    return TestClient(create_app(replace(settings, rate_limit_seconds=60.0)))


def test_a_launch_that_is_sent_again_is_the_same_planet(busy_room: TestClient):
    first, second = send_planet(busy_room), send_planet(busy_room)
    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json() == second.json()
    assert len(busy_room.get("/api/planets").json()["planets"]) == 1


def test_a_different_drawing_still_waits_for_its_turn(busy_room: TestClient):
    assert send_planet(busy_room).status_code == 200
    assert send_planet(busy_room, name="Another").status_code == 429


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "Another"},
        {"style": "ringed"},
        {"companions": "moon"},
        {"ring_color": "#123456"},
    ],
)
def test_a_planet_that_differs_is_another_planet(client: TestClient, changes):
    first, second = send_planet(client), send_planet(client, **changes)
    assert first.json()["planet_id"] != second.json()["planet_id"]


def test_another_tablet_may_send_the_same_drawing(app):
    first, second = (
        send_planet(TestClient(app, client=(address, 5000))) for address in ("10.0.0.7", "10.0.0.8")
    )
    assert first.json()["planet_id"] != second.json()["planet_id"]


def test_a_deleted_drawing_may_be_launched_again(client: TestClient):
    first = send_planet(client).json()["planet_id"]
    assert client.delete(f"/api/planets/{first}").status_code == 200
    second = send_planet(client).json()["planet_id"]
    assert [planet["id"] for planet in client.get("/api/planets").json()["planets"]] == [second]


def test_manifest_is_stored_and_exposed_with_planet_payload(client: TestClient):
    response = send_planet(client)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["body_color"] == "#ffffff"
    assert payload["drawing_manifest_url"].endswith(".drawing.json")

    stored = client.get(payload["drawing_manifest_url"])
    assert stored.status_code == 200
    canonical = stored.json()
    assert canonical["background_color"] == "#ffffff"
    assert [stroke["color"] for stroke in canonical["strokes"]] == ["#7b1fa2", "#43a047"]
    assert [stroke["stroke_id"] for stroke in canonical["strokes"]] == [
        "purple-top",
        "green-meridian",
    ]
    assert canonical["strokes"][0]["points"][0] == [0.08, 0.12]

    gallery = client.get("/api/planets?limit=12").json()["planets"]
    planet = next(item for item in gallery if item["id"] == payload["planet_id"])
    assert planet["drawing_manifest_url"] == payload["drawing_manifest_url"]


def test_missing_stroke_ids_are_canonicalized_for_manifest_v1(client: TestClient):
    manifest = json.loads(_manifest())
    for stroke in manifest["strokes"]:
        stroke.pop("stroke_id")

    response = client.post(
        "/api/upload",
        files={
            "file": ("planet.png", _png(), "image/png"),
            "manifest": (
                "drawing-manifest.json",
                json.dumps(manifest).encode(),
                "application/json",
            ),
        },
        data={"name": "Canonical IDs", "body_color": "#ffffff"},
    )
    assert response.status_code == 200, response.text
    canonical = client.get(response.json()["drawing_manifest_url"]).json()
    assert [stroke["stroke_id"] for stroke in canonical["strokes"]] == [
        "stroke-0000",
        "stroke-0001",
    ]


def test_duplicate_stroke_ids_are_rejected(client: TestClient):
    response = client.post(
        "/api/upload",
        files={
            "file": ("planet.png", _png(), "image/png"),
            "manifest": (
                "drawing-manifest.json",
                _manifest(duplicate_ids=True),
                "application/json",
            ),
        },
        data={"name": "Duplicate IDs", "body_color": "#ffffff"},
    )
    assert response.status_code == 400
    assert "stroke ids" in response.json()["detail"].lower()


def test_manifest_background_must_match_body_color_field(client: TestClient):
    response = client.post(
        "/api/upload",
        files={
            "file": ("planet.png", _png(), "image/png"),
            "manifest": ("drawing-manifest.json", _manifest("#112233"), "application/json"),
        },
        data={"name": "Mismatch", "body_color": "#ffffff"},
    )
    assert response.status_code == 400
    assert "background" in response.json()["detail"].lower()
