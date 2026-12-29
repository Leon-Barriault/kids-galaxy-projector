"""The one thing a phone without a card may do at the tablet door: get its app.

A new phone does not know the certificate of the room, so the link is a plain one.
It arrives at the port of the tablets, because a room opens no other port.
"""

import http.client
import json
import shutil

import pytest

from tests.helpers_gateway import LINUX_GATEWAY, WINDOWS_GATEWAY, real_gateway

pytestmark = pytest.mark.skipif(shutil.which("nginx") is None, reason="nginx is required")

CODE = "Zp3_w-8hQk2mT5vXy7RbNc"


@pytest.fixture(scope="module", params=[LINUX_GATEWAY, WINDOWS_GATEWAY], ids=["linux", "windows"])
def room(tmp_path_factory, request):
    folder = tmp_path_factory.mktemp("gateway")
    with real_gateway(folder, request.param) as port:
        yield port, folder


def ask(room, method: str, path: str, headers: dict[str, str] | None = None):
    connection = http.client.HTTPConnection("127.0.0.1", room[0], timeout=5)
    try:
        connection.request(method, path, headers=headers or {})
        answer = connection.getresponse()
        return answer, answer.read()
    finally:
        connection.close()


@pytest.mark.parametrize("path", [f"/get/{CODE}", f"/get/{CODE}/kids-galaxy.apk", "/get/old"])
def test_a_plain_link_reaches_the_server(room, path):
    answer, content = ask(room, "GET", path)
    assert answer.status == 200
    assert json.loads(content)["path"] == path


def test_a_phone_may_look_before_it_downloads(room):
    assert ask(room, "HEAD", f"/get/{CODE}/kids-galaxy.apk")[0].status == 200


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/health",
        "/setup",
        "/manager",
        "/api/planets",
        "/api/enroll",
        "/api/enroll/ca",
        "/static/index.html",
        "/get",
        "/get/",
        f"/get/{CODE}/",
        f"/get/{CODE}/../../api/planets",
        f"/get/{CODE}/%2e%2e/%2e%2e/api/planets",
        "/get/../api/planets",
        "/get/%2e%2e/api/planets",
        f"/get/{CODE}//api/planets",
        f"/get/{CODE}/kids-galaxy.apk/more",
        f"/get/{CODE}?next=/api/planets",
        "/get/" + "a" * 65,
        "//get/abc",
    ],
)
def test_every_other_plain_request_finds_nothing(room, path):
    assert ask(room, "GET", path)[0].status == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def test_nothing_can_be_sent_over_a_plain_link(room, method):
    assert ask(room, method, f"/get/{CODE}")[0].status in {403, 404, 405}


def test_a_phone_cannot_give_itself_a_role(room):
    claims = {
        "X-Kids-Galaxy-Role": "manager",
        "X-Kids-Galaxy-Client-Verified": "SUCCESS",
        "X-Kids-Galaxy-Client-Id": "0A",
        "X-Kids-Galaxy-Proxy": "something-else",
    }
    heard = json.loads(ask(room, "GET", f"/get/{CODE}", claims)[1])["headers"]
    assert heard["x-kids-galaxy-proxy"] == "mtls-gateway"
    assert heard.get("x-kids-galaxy-role", "") == ""
    assert heard.get("x-kids-galaxy-client-id", "") == ""
    assert heard.get("x-kids-galaxy-client-verified", "") != "SUCCESS"


def test_the_code_is_not_written_to_the_log(room):
    ask(room, "GET", f"/get/{CODE}")
    ask(room, "GET", "/api/planets")
    lines = (room[1] / "access.log").read_text(encoding="utf-8")
    assert CODE not in lines


def test_the_link_does_not_exist_on_the_secure_side(room):
    import ssl
    import urllib.error
    import urllib.request

    trusting = ssl.create_default_context()
    trusting.check_hostname = False
    trusting.verify_mode = ssl.CERT_NONE
    with pytest.raises(urllib.error.HTTPError) as refusal:
        urllib.request.urlopen(f"https://127.0.0.1:{room[0]}/get/{CODE}", context=trusting)
    assert refusal.value.code == 404
