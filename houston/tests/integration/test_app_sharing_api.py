"""An adult shares an app, a phone gets it, and the door closes behind it."""

import base64
import hashlib
import logging
import re
from functools import partial

import pytest
from fastapi.testclient import TestClient

from app import factory
from app.config import Settings
from app.i18n.catalog import render
from app.infrastructure.enrollment_store import JsonEnrollmentStore
from app.infrastructure.setup_probes import LocalNetworkProbe
from tests.helpers_apk import write_apk

GATEWAY = {"X-Kids-Galaxy-Proxy": "mtls-gateway"}
MANAGER = {**GATEWAY, "X-Kids-Galaxy-Client-Verified": "SUCCESS", "X-Kids-Galaxy-Role": "manager"}
KID = {**MANAGER, "X-Kids-Galaxy-Role": "kid"}
OWN_PAGE = {"Sec-Fetch-Site": "same-origin"}
HERE = ("127.0.0.1", 50_000)


@pytest.fixture
def settings(tmp_path) -> Settings:
    write_apk(tmp_path / "apps" / "app-release.apk", version_name="1.2.0")
    return Settings(
        upload_dir=tmp_path / "uploads",
        state_dir=tmp_path / "state",
        static_dir=tmp_path / "static",
        cert_dir=tmp_path / "certs",
        apps_dir=tmp_path / "apps",
        apps_folder_name="houston/apps",
        advertise=False,
        port=8443,
    )


@pytest.fixture
def room(settings, monkeypatch):
    monkeypatch.setattr(
        factory, "LocalNetworkProbe", partial(LocalNetworkProbe, lan_ip=lambda: "192.168.0.52")
    )
    return factory.create_app(settings)


def client(room, headers=None) -> TestClient:
    return TestClient(room, base_url="http://127.0.0.1:8000", client=HERE, headers=headers or {})


def share(room, role="kid") -> str:
    """The path in the link. The rest is the address of the computer."""
    answer = client(room, MANAGER).post(f"/api/admin/apps/{role}/link")
    assert answer.status_code == 200, answer.text
    assert answer.headers["cache-control"] == "no-store"
    link = answer.json()
    assert link["url"].startswith("http://192.168.0.52:8443/get/")
    assert base64.b64decode(link["qr_png_base64"]).startswith(b"\x89PNG")
    assert (link["ttl_seconds"], link["version"]) == (600, "1.2.0")
    return link["url"].removeprefix("http://192.168.0.52:8443")


def test_a_phone_gets_exactly_the_file_of_the_computer(room, settings):
    phone = client(room, GATEWAY)
    path = share(room)
    page = phone.get(path)
    assert page.status_code == 200
    (button,) = re.findall(r'<a class="download" href="([^"]+)"', page.text)
    file = phone.get(button)
    assert file.status_code == 200
    assert file.content == (settings.apps_dir / "app-release.apk").read_bytes()
    assert file.headers["content-type"] == "application/vnd.android.package-archive"
    assert 'filename="kids-galaxy.apk"' in file.headers["content-disposition"]
    assert file.headers["cache-control"] == "no-store"


def test_the_page_speaks_the_language_of_the_phone(room):
    path = share(room)
    english = client(room, GATEWAY).get(path).text
    french = client(room, {**GATEWAY, "Accept-Language": "fr-CA,fr;q=0.9"}).get(path).text
    assert "Kids Galaxy for this tablet or phone" in english
    assert "Version 1.2.0 · 1 MB · Android 8 or newer" in english
    assert "This link closes in 10 minutes." in english
    assert '<html lang="fr">' in french
    assert "Kids Galaxy pour cette tablette ou ce téléphone" in french
    assert "Ce lien ferme dans 10 minutes." in french
    assert "{" not in re.sub(
        r"<(style|script)>.*?</\1>|data-minutes=\"[^\"]*\"", "", french, flags=re.S
    )


def test_the_page_needs_nothing_else_and_runs_only_its_own_script(room):
    page = client(room, GATEWAY).get(share(room))
    assert not re.findall(r'(?:src|href)="(?!data:|/get/)', page.text)
    assert "url(" in page.text and not re.findall(r"url\((?!data:)", page.text)
    policy = page.headers["content-security-policy"]
    assert "unsafe" not in policy and "default-src 'none'" in policy
    for tag in ("style", "script"):
        (text,) = re.findall(rf"<{tag}>(.*?)</{tag}>", page.text, flags=re.S)
        print_of_it = base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
        assert f"{tag}-src 'sha256-{print_of_it}'" in policy


def test_an_iphone_is_told_that_it_needs_android(room):
    safari = "Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15"
    page = client(room, {**GATEWAY, "user-agent": safari}).get(share(room))
    assert "This app needs Android" in page.text
    assert ".apk" not in page.text


@pytest.mark.parametrize("what", ["stopped", "new one", "wrong code", "wrong file", "file removed"])
def test_a_closed_door_shows_a_page_and_no_file(room, settings, what):
    path = share(room)
    file = f"{path}/kids-galaxy.apk"
    if what == "stopped":
        assert client(room, MANAGER).delete("/api/admin/apps/kid/link").status_code == 200
    if what == "new one":
        share(room)
    if what == "wrong code":
        path, file = "/get/abc", "/get/abc/kids-galaxy.apk"
    if what == "wrong file":
        file = f"{path}/kids-galaxy-manager.apk"
    if what == "file removed":
        (settings.apps_dir / "app-release.apk").unlink()
    phone = client(room, {**GATEWAY, "Accept-Language": "fr"})
    for closed in [file] if what.endswith(("file", "removed")) else [path, file]:
        answer = phone.get(closed)
        assert answer.status_code == 404
        assert answer.headers["content-type"].startswith("text/html")
        assert "Ce lien est fermé" in answer.text
        assert "PK" not in answer.text[:10]


def test_no_link_survives_a_restart(room, settings):
    path = share(room)
    assert client(factory.create_app(settings), GATEWAY).get(path).status_code == 404


def test_a_browser_may_fetch_the_file_in_pieces(room, settings):
    whole = (settings.apps_dir / "app-release.apk").read_bytes()
    file = f"{share(room)}/kids-galaxy.apk"
    phone = client(room, GATEWAY)
    assert phone.head(file).headers["content-length"] == str(len(whole))
    first = phone.get(file, headers={"Range": "bytes=0-99"})
    second = phone.get(file, headers={"Range": "bytes=100-"})
    assert (first.status_code, second.status_code) == (206, 206)
    assert first.content + second.content == whole
    phone.get(file)
    link = client(room, MANAGER).get("/api/admin/apps").json()["apps"]["kid"]["link"]
    assert link["downloads"] == 2
    assert 595 <= link["seconds_left"] <= 600


def test_the_adult_sees_what_can_be_shared_and_what_is_missing(room, settings):
    manager = client(room, {**MANAGER, "Accept-Language": "fr"})
    apps = manager.get("/api/admin/apps").json()["apps"]
    assert apps["kid"] == {
        "version": "1.2.0",
        "size": (settings.apps_dir / "app-release.apk").stat().st_size,
        "problem": None,
        "link": None,
    }
    assert apps["manager"]["version"] is None
    assert apps["manager"]["problem"] == render("fr", "app_missing", folder="houston/apps")
    refused = manager.post("/api/admin/apps/manager/link")
    assert refused.status_code == 409
    assert refused.json()["detail"] == apps["manager"]["problem"]
    write_apk(settings.apps_dir / "m.apk", "com.kidsgalaxy.manager", version_name="1.2.0")
    assert share(room, "manager")


def test_an_app_that_holds_a_card_is_never_shared(room, settings):
    write_apk(settings.apps_dir / "app-release.apk", more={"assets/client.p12": b"secret"})
    refused = client(room, MANAGER).post("/api/admin/apps/kid/link")
    assert refused.status_code == 409
    assert "ID card" in refused.json()["detail"]


@pytest.mark.parametrize("headers", [KID, GATEWAY, {}, OWN_PAGE])
def test_only_the_manager_can_open_the_door(room, headers):
    stranger = client(room, headers)
    for method, path in (
        ("GET", "/api/admin/apps"),
        ("POST", "/api/admin/apps/kid/link"),
        ("DELETE", "/api/admin/apps/kid/link"),
        ("GET", "/api/admin/wifi"),
        ("PUT", "/api/admin/wifi"),
        ("DELETE", "/api/admin/wifi"),
    ):
        body = {"name": "Room", "password": "planets4ever"} if method == "PUT" else None
        assert stranger.request(method, path, json=body).status_code == 403, (method, path)


def test_the_wifi_is_typed_once(room, settings):
    manager = client(room, MANAGER)
    assert manager.get("/api/admin/wifi").status_code == 404
    assert manager.get("/api/admin/apps").json()["wifi_name"] is None
    saved = manager.put("/api/admin/wifi", json={"name": "KidsGalaxy", "password": "planets4ever"})
    assert saved.status_code == 200
    assert saved.headers["cache-control"] == "no-store"
    assert saved.json()["qr_payload"] == "WIFI:T:WPA;S:KidsGalaxy;P:planets4ever;;"
    again = client(factory.create_app(settings), MANAGER)
    assert again.get("/api/admin/wifi").json() == saved.json()
    overview = again.get("/api/admin/apps")
    assert overview.json()["wifi_name"] == "KidsGalaxy"
    assert "planets4ever" not in overview.text
    assert again.delete("/api/admin/wifi").status_code == 200
    assert again.get("/api/admin/wifi").status_code == 404


def test_a_wifi_that_cannot_exist_is_explained(room):
    manager = client(room, {**MANAGER, "Accept-Language": "fr"})
    refused = manager.put("/api/admin/wifi", json={"name": "KidsGalaxy", "password": "court"})
    assert refused.status_code == 400
    assert "8 à 63" in refused.json()["detail"]


def test_the_setup_page_shares_too_for_whoever_has_the_setup_code(room, settings):
    store = JsonEnrollmentStore(settings.state_dir)
    page = client(room, OWN_PAGE)
    assert page.get("/api/setup/apps").status_code == 403
    store.unlock_setup(4_000_000_000)
    code = {"X-Kids-Galaxy-Setup-Code": store.setup_code()}
    assert page.get("/api/setup/apps", headers=code).json()["apps"]["kid"]["version"] == "1.2.0"
    link = page.post("/api/setup/apps/kid/link", headers=code)
    assert link.status_code == 200
    assert client(room, GATEWAY).get(link.json()["url"][24:]).status_code == 200
    assert page.delete("/api/setup/apps/kid/link", headers=code).status_code == 200
    wifi = {"name": "KidsGalaxy", "password": "planets4ever"}
    assert page.put("/api/setup/wifi", json=wifi, headers=code).status_code == 200
    wrong = {"X-Kids-Galaxy-Setup-Code": "WRONGCOD"}
    assert page.get("/api/setup/wifi", headers=wrong).status_code == 403
    tablet = client(room, {**MANAGER, **code})
    assert tablet.get("/api/setup/apps").status_code == 404
    store.unlock_setup(0)
    assert page.get("/api/setup/apps", headers=code).status_code == 409


def test_the_code_stays_out_of_the_logs_and_of_the_health_page(room, caplog):
    path = share(room)
    code = path.removeprefix("/get/")
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("192.168.0.9:1234", "GET", f"{path}/kids-galaxy.apk", "1.1", 200),
        None,
    )
    assert logging.getLogger("uvicorn.access").filter(record)
    assert code not in record.getMessage()
    assert '"GET /get/***/kids-galaxy.apk HTTP/1.1" 200' in record.getMessage()
    caplog.set_level(logging.DEBUG)
    client(room, GATEWAY).get(f"{path}/kids-galaxy.apk")
    client(room, MANAGER).delete("/api/admin/apps/kid/link")
    client(room, GATEWAY).get(path)
    ours = [line.getMessage() for line in caplog.records if line.name.startswith("app.")]
    assert any("downloaded" in line for line in ours)
    assert not any(code in line for line in ours)
    health = client(room, MANAGER).get("/api/admin/room-health")
    assert health.status_code == 200
    assert "/get/" not in health.text
