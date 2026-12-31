"""The manager tools in the browser of the room computer, behind a PIN."""

import os

import pytest
from fastapi.testclient import TestClient

from app.api.auth import PROXY_MARKER
from app.config import Settings
from app.domain.manager_page import TRIES, WAIT_SECONDS
from app.factory import create_app
from app.i18n.catalog import render

PIN = {"pin": "204713"}
WRONG_PIN = {"pin": "918273"}
HERE = ("127.0.0.1", 50_000)
OWN_PAGE = {"Sec-Fetch-Site": "same-origin"}

MANAGER_ROUTES = [
    ("GET", "/api/admin/room-health"),
    ("GET", "/api/admin/tablets"),
    ("GET", "/api/admin/planets/{id}/preview.png"),
    ("GET", "/api/admin/planets/{id}/print.png"),
    ("GET", "/api/admin/planets/{id}/print.pdf"),
    ("GET", "/api/admin/planets/{id}/model.stl"),
    ("PUT", "/api/behavior"),
    ("POST", "/api/planets/clear-names"),
    ("DELETE", "/api/planets/{id}"),
    ("DELETE", "/api/planets"),
]


@pytest.fixture
def app(tmp_path):
    static = tmp_path / "static" / "manager"
    static.mkdir(parents=True)
    (static / "index.html").write_text(
        '<head><script type="module" src="/static/manager/main.js"></script></head>',
        encoding="utf-8",
    )
    return create_app(
        Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            cert_dir=tmp_path / "certs",
            rate_limit_seconds=0.0,
            advertise=False,
            authorization_enabled=True,
        )
    )


def browser(app, *, peer=HERE, address="http://127.0.0.1:8000", headers=OWN_PAGE) -> TestClient:
    """A browser window: where it runs, what its address bar says, and who sends."""
    return TestClient(app, base_url=address, client=peer, headers=headers)


@pytest.fixture
def page(app):
    """The page after its first PIN was chosen."""
    client = browser(app)
    assert client.post("/api/manager-page/pin", json=PIN).status_code == 200
    return client


@pytest.fixture
def planet_id(app, make_png_bytes):
    tablet = browser(
        app,
        headers={
            "X-Kids-Galaxy-Proxy": PROXY_MARKER,
            "X-Kids-Galaxy-Client-Verified": "SUCCESS",
            "X-Kids-Galaxy-Role": "kid",
        },
    )
    sent = tablet.post(
        "/api/upload",
        files={"file": ("planet.png", make_png_bytes(), "image/png")},
        data={"name": "Océana"},
    )
    assert sent.status_code == 200, sent.text
    return sent.json()["planet_id"]


def ask(client: TestClient, method: str, path: str, planet_id: str) -> int:
    body = {"json": {}} if method in {"PUT", "POST"} else {}
    return client.request(method, path.format(id=planet_id), **body).status_code


# -------------------------------------------------------------- the page itself


def test_the_page_opens_on_the_room_computer(app):
    page = browser(app).get("/manager")

    assert page.status_code == 200
    assert page.headers["cache-control"] == "no-store"
    # Assets are versioned like the wall's, so an update is never half applied.
    assert "/static/r/" in page.text
    policy = page.headers["content-security-policy"]
    assert "script-src 'self'" in policy
    assert "unsafe" not in policy


@pytest.mark.parametrize("path", ["/manager", "/api/manager-page/status"])
@pytest.mark.parametrize(
    "elsewhere",
    [
        {"peer": ("192.168.137.20", 50_000)},
        {"headers": {**OWN_PAGE, "X-Kids-Galaxy-Proxy": PROXY_MARKER}},
        {"address": "http://evil.example:8000"},
        {"address": "http://192.168.137.1:8000"},
    ],
    ids=["another computer", "a tablet through the gateway", "another name", "the room's address"],
)
def test_the_page_does_not_exist_anywhere_else(app, path, elsewhere):
    assert browser(app, **elsewhere).get(path).status_code == 404


def test_the_bench_can_try_the_page_through_docker(tmp_path):
    """Docker's bridge hides that the request came from this computer."""
    static = tmp_path / "static" / "manager"
    static.mkdir(parents=True)
    (static / "index.html").write_text("<head></head>", encoding="utf-8")
    settings = {
        "upload_dir": tmp_path / "uploads",
        "state_dir": tmp_path / "state",
        "static_dir": tmp_path / "static",
        "cert_dir": tmp_path / "certs",
        "advertise": False,
    }
    bridge = ("172.18.0.1", 50_000)
    bench = create_app(Settings(insecure_dev=True, authorization_enabled=False, **settings))
    assert browser(bench, peer=bridge).get("/manager").status_code == 200
    outside = browser(bench, peer=bridge, address="http://192.168.1.5:8000")
    assert outside.get("/manager").status_code == 404

    room = create_app(Settings(**settings))
    assert browser(room, peer=bridge).get("/manager").status_code == 404


# ------------------------------------------------------------- who may do what


@pytest.mark.parametrize(("method", "path"), MANAGER_ROUTES)
def test_nothing_is_allowed_before_the_pin(app, planet_id, method, path):
    assert ask(browser(app), method, path, planet_id) == 403


@pytest.mark.parametrize(("method", "path"), MANAGER_ROUTES)
def test_the_pin_opens_the_tools(page, planet_id, method, path):
    assert ask(page, method, path, planet_id) == 200


@pytest.mark.parametrize(
    "sender",
    [
        {"Sec-Fetch-Site": "cross-site"},
        # Another program of this computer, on another port, counts as the same site.
        {"Sec-Fetch-Site": "same-site", "Origin": "http://127.0.0.1:3000"},
        {"Sec-Fetch-Site": "none"},
        {"Origin": "http://127.0.0.1:3000"},
        {},
    ],
    ids=["another site", "another port", "typed address", "old browser, other origin", "no word"],
)
def test_another_page_cannot_borrow_the_open_page(app, page, planet_id, sender):
    other = browser(app, headers=sender)
    other.cookies = page.cookies
    assert ask(other, "DELETE", "/api/planets/{id}", planet_id) == 403
    assert ask(other, "GET", "/api/admin/planets/{id}/print.png", planet_id) == 403


def test_a_browser_without_fetch_metadata_is_known_by_its_origin(app, page, planet_id):
    old = browser(app, headers={"Origin": "http://127.0.0.1:8000"})
    old.cookies = page.cookies
    assert ask(old, "DELETE", "/api/planets/{id}", planet_id) == 200


def test_a_name_that_points_here_cannot_borrow_the_open_page(app, page, planet_id):
    """DNS rebinding: evil.example answers with 127.0.0.1."""
    rebound = browser(app, address="http://evil.example:8000")
    rebound.headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in page.cookies.items())
    assert ask(rebound, "DELETE", "/api/planets/{id}", planet_id) == 403


@pytest.mark.parametrize("role", ["kid", "projector", ""])
def test_the_cookie_is_worth_nothing_on_a_tablet(app, page, planet_id, role):
    tablet = browser(
        app,
        headers={
            **OWN_PAGE,
            "X-Kids-Galaxy-Proxy": PROXY_MARKER,
            "X-Kids-Galaxy-Client-Verified": "SUCCESS",
            "X-Kids-Galaxy-Role": role,
        },
    )
    tablet.cookies = page.cookies
    assert ask(tablet, "DELETE", "/api/planets/{id}", planet_id) == 403


def test_the_wall_keeps_its_own_rights_next_to_an_open_page(page, planet_id, make_png_bytes):
    """Both pages can live in one browser, so the wall may carry the cookie too."""
    snapshot = page.put(
        f"/api/admin/planets/{planet_id}/rendered-preview.png",
        content=make_png_bytes(width=700, height=700),
    )
    assert snapshot.status_code == 200, snapshot.text
    # And the open page is no kid tablet.
    upload = page.post("/api/upload", files={"file": ("planet.png", make_png_bytes(), "image/png")})
    assert upload.status_code == 403


# ------------------------------------------------------------- the PIN and lock


def test_the_cookie_cannot_be_read_or_sent_by_other_pages(app):
    answer = browser(app).post("/api/manager-page/pin", json=PIN)
    cookie = answer.headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "domain=" not in cookie
    # It ends with the browser. The ten minutes are kept by the server.
    assert "max-age" not in cookie
    assert "expires" not in cookie
    assert answer.headers["cache-control"] == "no-store"
    assert answer.json()["unlocked"] is True


def test_the_page_says_what_it_needs(app):
    client = browser(app)
    fresh = client.get("/api/manager-page/status")
    assert fresh.headers["cache-control"] == "no-store"
    assert fresh.json() == {
        "pin_chosen": False,
        "unlocked": False,
        "tries_left": TRIES,
        "wait_seconds": 0,
        "locks_in_seconds": 0,
        "language": "en",
        "platform": "windows" if os.name == "nt" else "linux",
    }
    client.post("/api/manager-page/pin", json=PIN)
    assert client.get("/api/manager-page/status").json()["unlocked"] is True


def test_locking_the_page_closes_the_tools(page, planet_id):
    assert page.post("/api/manager-page/lock").status_code == 200
    assert ask(page, "GET", "/api/admin/planets/{id}/preview.png", planet_id) == 403
    assert page.get("/api/manager-page/status").json()["unlocked"] is False
    assert page.post("/api/manager-page/activity").status_code == 403

    assert page.post("/api/manager-page/unlock", json=PIN).status_code == 200
    assert page.post("/api/manager-page/activity").json()["unlocked"] is True


def test_five_wrong_pins_make_the_page_wait(app, page):
    child = browser(app)
    for left in range(TRIES - 1, 0, -1):
        wrong = child.post("/api/manager-page/unlock", json=WRONG_PIN)
        assert (wrong.status_code, wrong.json()["code"]) == (403, "pin_wrong")
        assert child.get("/api/manager-page/status").json()["tries_left"] == left

    fifth = child.post("/api/manager-page/unlock", json=WRONG_PIN)
    assert (fifth.status_code, fifth.json()["code"]) == (429, "pin_wait")
    # A reload, another window and the right PIN all have to wait.
    reloaded = browser(app)
    assert reloaded.post("/api/manager-page/unlock", json=PIN).status_code == 429
    wait = reloaded.get("/api/manager-page/status").json()["wait_seconds"]
    assert WAIT_SECONDS - 5 < wait <= WAIT_SECONDS
    # The adult who already works on the page is not thrown out.
    assert page.get("/api/admin/room-health").status_code == 200


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [({"pin": "12"}, 400, "pin_format"), ({"pin": "111111"}, 400, "pin_easy")],
)
def test_a_poor_first_pin_is_refused(app, body, status, code):
    answer = browser(app).post("/api/manager-page/pin", json=body)
    assert (answer.status_code, answer.json()["code"]) == (status, code)


def test_the_first_pin_cannot_be_replaced_by_the_next_person(app, page):
    answer = browser(app).post("/api/manager-page/pin", json=WRONG_PIN)
    assert (answer.status_code, answer.json()["code"]) == (409, "pin_chosen")


def test_a_pin_chosen_by_another_page_is_refused(app):
    foreign = browser(app, headers={"Sec-Fetch-Site": "cross-site"})
    assert foreign.post("/api/manager-page/pin", json=PIN).status_code == 403
    assert browser(app).get("/api/manager-page/status").json()["pin_chosen"] is False


def test_the_sentences_follow_the_language_of_the_page(app, page):
    answer = browser(app).post(
        "/api/manager-page/unlock", json=WRONG_PIN, headers={"Accept-Language": "fr"}
    )
    assert answer.json()["detail"] == render("fr", "manager_pin_wrong")
