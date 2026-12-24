import json

from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app


def manifest_payload():
    manifest = {
        "version": 1,
        "coordinate_space": "normalized-canvas-v1",
        "canvas": {"width": 64, "height": 64},
        "background_color": "#ff0000",
        "background_explicit": True,
        "strokes": [
            {
                "order": 0,
                "color": "#7b1fa2",
                "width_px": 8,
                "width_normalized": 0.125,
                "points": [[0.1, 0.2], [0.5, 0.18], [0.9, 0.2]],
            }
        ],
        "raster": {
            "background_fill": "solid",
            "stroke_cap": "round",
            "stroke_join": "round",
            "stroke_order": "oldest-to-newest",
        },
    }
    return manifest


def upload(client: TestClient, png: bytes, name: str) -> dict:
    manifest = manifest_payload()
    response = client.post(
        "/api/upload",
        files={
            "file": ("planet.png", png, "image/png"),
            "manifest": ("drawing-manifest.json", json.dumps(manifest), "application/json"),
        },
        data={"name": name},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_gallery_planets_receive_distinct_orbit_slots(tmp_path, make_png_bytes):
    png = make_png_bytes()
    client = TestClient(
        create_app(
            Settings(
                upload_dir=tmp_path / "uploads",
                state_dir=tmp_path / "state",
                static_dir=tmp_path / "static",
                rate_limit_seconds=0.0,
                authorization_enabled=False,
            )
        )
    )
    for index in range(6):
        upload(client, png, f"World {index}")

    planets = client.get("/api/planets").json()["planets"]
    slots = [planet["orbit_slot"] for planet in planets]
    assert len(slots) == 6
    assert len(set(slots)) == 6


def test_deleting_a_planet_does_not_reassign_remaining_orbit_slots(tmp_path, make_png_bytes):
    png = make_png_bytes()
    client = TestClient(
        create_app(
            Settings(
                upload_dir=tmp_path / "uploads",
                state_dir=tmp_path / "state",
                static_dir=tmp_path / "static",
                rate_limit_seconds=0.0,
                authorization_enabled=False,
            )
        )
    )
    first = upload(client, png, "One")
    second = upload(client, png, "Two")
    before = {
        planet["id"]: planet["orbit_slot"]
        for planet in client.get("/api/planets").json()["planets"]
    }

    assert client.delete(f"/api/planets/{first['planet_id']}").status_code == 200
    remaining = client.get("/api/planets").json()["planets"]
    assert remaining[0]["id"] == second["planet_id"]
    assert remaining[0]["orbit_slot"] == before[second["planet_id"]]
