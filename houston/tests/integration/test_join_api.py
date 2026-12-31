"""A tablet joins without a code, over the real routes."""

import hashlib

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app
from app.infrastructure.certificate_signer import LocalEnrollmentSigner
from tests.helpers_enrollment import make_csr, write_enrollment_pki

GATEWAY = {"X-Kids-Galaxy-Proxy": "mtls-gateway"}
MANAGER = {**GATEWAY, "X-Kids-Galaxy-Client-Verified": "SUCCESS", "X-Kids-Galaxy-Role": "manager"}
WORD = "0f" * 16
HERE = ("127.0.0.1", 50_000)


@pytest.fixture
def room(tmp_path):
    (tmp_path / "certs").mkdir()
    write_enrollment_pki(tmp_path / "certs")
    settings = Settings(
        upload_dir=tmp_path / "uploads",
        state_dir=tmp_path / "state",
        static_dir=tmp_path / "static",
        cert_dir=tmp_path / "certs",
        advertise=False,
        port=8443,
    )
    signer = LocalEnrollmentSigner(settings.cert_dir, settings.state_dir)
    return create_app(settings, certificate_signer=signer)


def client(room, headers) -> TestClient:
    return TestClient(room, base_url="http://127.0.0.1:8000", client=HERE, headers=headers)


def question(tmp_path) -> dict:
    promise = hashlib.sha256(WORD.encode()).hexdigest()
    return {"role": "kid", "csr": make_csr(tmp_path), "commitment": promise}


def test_a_tablet_joins_once_the_adult_allows_it(room, tmp_path):
    tablet, adult = client(room, GATEWAY), client(room, MANAGER)
    closed = tablet.post("/api/join", json=question(tmp_path))
    assert (closed.status_code, closed.json()["code"]) == (409, "join_closed")

    assert adult.post("/api/admin/join", json={"role": "kid"}).json() == {"requests": []}
    asked = tablet.post("/api/join", json=question(tmp_path)).json()
    path = f"/api/join/{asked['id']}"
    assert tablet.post(path, json={"word": WORD}).json() == {"state": "waiting"}
    [seen] = adult.post("/api/admin/join", json={"role": "kid"}).json()["requests"]
    assert seen["id"] == asked["id"]
    assert len(seen["number"]) == 6

    assert adult.post(f"/api/admin/join/{seen['id']}/allow").status_code == 200
    card = tablet.post(path, json={"word": WORD})
    assert card.headers["cache-control"] == "no-store"
    assert card.json()["state"] == "allowed"
    assert "BEGIN CERTIFICATE" in card.json()["certificate"]


@pytest.mark.parametrize("headers", [GATEWAY, {**MANAGER, "X-Kids-Galaxy-Role": "kid"}])
@pytest.mark.parametrize("path", ["", "/some-id/allow", "/some-id/refuse"])
def test_only_an_adult_decides(room, headers, path):
    answer = client(room, headers).post(f"/api/admin/join{path}", json={"role": "kid"})
    assert answer.status_code == 403


def test_the_setup_side_needs_the_setup_code(room):
    answer = client(room, {"Sec-Fetch-Site": "same-origin"}).post(
        "/api/setup/join", json={"role": "manager"}
    )
    assert answer.status_code == 403
