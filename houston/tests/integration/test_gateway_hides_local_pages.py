"""The tablet door must not lead to the pages of the room computer."""

import shutil
import ssl
import urllib.error
import urllib.request

import pytest

from tests.helpers_gateway import LINUX_GATEWAY, WINDOWS_GATEWAY, real_gateway

pytestmark = pytest.mark.skipif(shutil.which("nginx") is None, reason="nginx is required")


@pytest.fixture(scope="module", params=[LINUX_GATEWAY, WINDOWS_GATEWAY], ids=["linux", "windows"])
def door(tmp_path_factory, request):
    with real_gateway(tmp_path_factory.mktemp("gateway"), request.param) as port:
        yield port


def status_of(port: int, path: str) -> int:
    trusting = ssl.create_default_context()
    trusting.check_hostname = False
    trusting.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(f"https://127.0.0.1:{port}{path}", context=trusting) as answer:
            return answer.status
    except urllib.error.HTTPError as error:
        return error.code


@pytest.mark.parametrize(
    "path",
    [
        "/setup",
        "/api/setup/status",
        "/api/setup/wizard",
        "/manager",
        "/manager/",
        "/manager?x=1",
        "/api/manager-page/status",
        "/api/manager-page/unlock",
    ],
)
def test_a_tablet_does_not_find_the_pages_of_the_computer(door, path):
    assert status_of(door, path) == 404


@pytest.mark.parametrize("path", ["/health", "/api/planets", "/api/galaxy"])
def test_the_rest_still_goes_through(door, path):
    assert status_of(door, path) == 200
