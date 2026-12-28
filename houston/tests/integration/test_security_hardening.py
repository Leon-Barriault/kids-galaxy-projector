"""Security guards added for fail-closed defaults and upload handling."""

from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.config import Settings
from app.factory import create_app

VERIFIED = "SUCCESS"


def _client(tmp_path, **overrides) -> TestClient:
    values = {
        "upload_dir": tmp_path / "uploads",
        "static_dir": tmp_path / "static",
        "rate_limit_seconds": 0.0,
        "advertise": False,
        "authorization_enabled": True,
        "trusted_role_proxy_hosts": ("testclient",),
    }
    values.update(overrides)
    return TestClient(create_app(Settings(**values)))


def _headers(role: str) -> dict[str, str]:
    return {
        "X-Kids-Galaxy-Proxy": PROXY_MARKER,
        "X-Kids-Galaxy-Role": role,
        "X-Kids-Galaxy-Client-Verified": VERIFIED,
    }


def _manifest() -> bytes:
    return json.dumps(
        {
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
                    "points": [[0.12, 0.16], [0.5, 0.18], [0.88, 0.15]],
                }
            ],
            "raster": {
                "background_fill": "solid",
                "stroke_cap": "round",
                "stroke_join": "round",
                "stroke_order": "oldest-to-newest",
            },
        }
    ).encode()


def test_from_env_defaults_to_authorization_on(tmp_path):
    settings = Settings.from_env(
        {
            "UPLOAD_DIR": str(tmp_path / "uploads"),
            "STATIC_DIR": str(tmp_path / "static"),
            "ADVERTISE": "false",
        }
    )
    assert settings.authorization_enabled is True
    client = TestClient(create_app(settings))
    denied = client.post(
        "/api/upload",
        files={
            "file": ("planet.png", b"not-an-image", "image/png"),
            "manifest": ("drawing.json", _manifest(), "application/json"),
        },
        data={"name": "Hidden"},
    )
    assert denied.status_code == 403


def test_uploads_require_projector_or_manager(tmp_path, make_png_bytes):
    client = _client(tmp_path)
    upload = client.post(
        "/api/upload",
        headers=_headers("kid"),
        files={
            "file": ("planet.png", make_png_bytes(), "image/png"),
            "manifest": ("drawing.json", _manifest(), "application/json"),
        },
        data={"name": "Secret Name"},
    )
    assert upload.status_code == 200, upload.text
    png_url = upload.json()["url"]
    manifest_url = upload.json()["drawing_manifest_url"]
    metadata_name = png_url.rsplit("/", 1)[-1].replace(".png", ".json")

    # TestClient is a trusted loopback peer, so a bare request is the projector.
    assert client.get(png_url).status_code == 200
    assert client.get(png_url, headers=_headers("kid")).status_code == 403
    assert client.get(png_url, headers=_headers("projector")).status_code == 200
    assert client.get(manifest_url, headers=_headers("manager")).status_code == 200
    assert client.get(f"/uploads/{metadata_name}", headers=_headers("manager")).status_code == 404

    lan_client = _client(tmp_path, trusted_role_proxy_hosts=("127.0.0.1",))
    assert lan_client.get(png_url).status_code == 403
    assert lan_client.get(manifest_url).status_code == 403


def test_upload_logs_planet_id_without_the_child_name(tmp_path, make_png_bytes, caplog):
    client = _client(tmp_path, authorization_enabled=False)
    with caplog.at_level(logging.INFO):
        upload = client.post(
            "/api/upload",
            files={
                "file": ("planet.png", make_png_bytes(), "image/png"),
                "manifest": ("drawing.json", _manifest(), "application/json"),
            },
            data={"name": "ZebulonQuill"},
        )
    assert upload.status_code == 200, upload.text
    planet_id = upload.json()["planet_id"]
    joined = "\n".join(record.getMessage() for record in caplog.records)
    assert planet_id in joined
    assert "ZebulonQuill" not in joined


def test_malformed_content_length_is_a_bad_request(tmp_path):
    client = _client(tmp_path, authorization_enabled=False)
    response = client.get("/health", headers={"Content-Length": "not-a-number"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid Content-Length header."
    assert "too large" not in response.json()["detail"].lower()


def test_oversized_content_length_is_rejected_before_the_handler(tmp_path):
    client = _client(tmp_path, authorization_enabled=False, max_file_size=1024)
    response = client.post(
        "/api/upload",
        content=b"x" * (client.app.state.settings.max_request_bytes + 1),
        headers={"Content-Type": "application/octet-stream"},
    )
    assert response.status_code == 413


def test_security_headers_are_present(tmp_path):
    client = _client(tmp_path, authorization_enabled=False)
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
