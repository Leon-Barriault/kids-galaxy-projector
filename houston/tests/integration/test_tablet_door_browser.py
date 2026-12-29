"""A desktop browser on the tablet door sees a page, not raw JSON."""

from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.config import Settings
from app.factory import create_app

GATEWAY = {
    "X-Kids-Galaxy-Proxy": PROXY_MARKER,
    "X-Kids-Galaxy-Client-Verified": "NONE",
}


def _client(tmp_path) -> TestClient:
    app = create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            rate_limit_seconds=0.0,
            authorization_enabled=True,
            trusted_role_proxy_hosts=("testclient",),
        )
    )
    return TestClient(app)


def test_a_browser_without_a_card_sees_a_friendly_page(tmp_path):
    client = _client(tmp_path)
    answer = client.get(
        "/",
        headers={**GATEWAY, "Accept": "text/html", "Accept-Language": "en"},
    )
    assert answer.status_code == 403
    assert "text/html" in answer.headers["content-type"]
    assert "This door is only for linked tablets" in answer.text
    assert "Link a tablet" in answer.text
    assert "This client is not allowed to do that" not in answer.text


def test_a_french_browser_sees_the_french_page(tmp_path):
    client = _client(tmp_path)
    answer = client.get(
        "/",
        headers={**GATEWAY, "Accept": "text/html", "Accept-Language": "fr-CA"},
    )
    assert answer.status_code == 403
    assert "Cette porte est seulement pour les tablettes associées" in answer.text
    assert "Jumeler une tablette" in answer.text


def test_an_api_call_without_a_card_still_gets_json(tmp_path):
    client = _client(tmp_path)
    answer = client.get(
        "/api/planets",
        headers={**GATEWAY, "Accept": "text/html"},
    )
    assert answer.status_code == 403
    assert answer.json()["detail"] == "This client is not allowed to do that"
