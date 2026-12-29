"""A tablet that the room refuses hears it in words that its app knows.

nginx alone answers 400 with a page of its own, and the kid app reads that as a bad
drawing. The server itself says 403 for a removed tablet, and both apps then show how
to link the tablet again.
"""

import http.client
import json
import shutil
import ssl
import uuid
from functools import partial
from pathlib import Path

import pytest

from app.domain.enrollment import TabletRole, new_serial_hex
from app.infrastructure.certificate_signer import LocalEnrollmentSigner
from tests.helpers_enrollment import (
    let_the_cancel_list_expire,
    make_csr,
    write_enrollment_pki,
)
from tests.helpers_gateway import LINUX_GATEWAY, WINDOWS_GATEWAY, real_gateway

pytestmark = pytest.mark.skipif(shutil.which("nginx") is None, reason="nginx is required")

BOTH_ROOMS = pytest.mark.parametrize(
    "gateway", [LINUX_GATEWAY, WINDOWS_GATEWAY], ids=["linux", "windows"]
)
YEARS = {
    "good": ("20260101000000Z", "20400101000000Z"),
    "cancelled": ("20260101000000Z", "20400101000000Z"),
    "too old": ("20240101000000Z", "20250101000000Z"),
    "from tomorrow": ("20400101000000Z", "20410101000000Z"),
}


def link_tablet(certs: Path, card: Path, years: tuple[str, str]) -> str:
    """Sign a card in the room, as the signer does after a QR code. Return its serial."""
    card.mkdir(parents=True)
    serial = new_serial_hex()
    pem = LocalEnrollmentSigner(certs, certs.parent / "state").sign_tablet(
        make_csr(card),
        role=TabletRole.KID,
        common_name=f"tablet-{uuid.uuid4()}",
        serial_hex=serial,
        not_before=years[0],
        not_after=years[1],
    )
    (card / "tablet.crt").write_text(
        pem + (certs / "enrollment-ca.crt").read_text(encoding="utf-8"), encoding="utf-8"
    )
    return serial


def link_tablets(cards: Path, certs: Path) -> None:
    serials = {name: link_tablet(certs, cards / name, years) for name, years in YEARS.items()}
    signer = LocalEnrollmentSigner(certs, certs.parent / "state")
    signer.revoke_serial(serials["cancelled"], legacy=False)
    elsewhere = cards.parent / "another room" / "certs"
    write_enrollment_pki(elsewhere)
    link_tablet(elsewhere, cards / "of another room", YEARS["good"])


@pytest.fixture(scope="module", params=[LINUX_GATEWAY, WINDOWS_GATEWAY], ids=["linux", "windows"])
def room(tmp_path_factory, request):
    folder = tmp_path_factory.mktemp("gateway")
    cards = folder / "cards"
    with real_gateway(folder, request.param, prepare=partial(link_tablets, cards)) as port:
        yield port, cards


def ask(port: int, card: Path, method: str = "GET", path: str = "/api/session", body=None):
    trusting = ssl.create_default_context()
    trusting.check_hostname = False
    trusting.verify_mode = ssl.CERT_NONE
    trusting.load_cert_chain(card / "tablet.crt", card / "tablet.key")
    connection = http.client.HTTPSConnection("127.0.0.1", port, timeout=10, context=trusting)
    try:
        connection.request(method, path, body=body)
        answer = connection.getresponse()
        return answer.status, json.loads(answer.read())
    finally:
        connection.close()


def test_a_good_card_reaches_the_server(room):
    port, cards = room
    status, asked = ask(port, cards / "good")
    assert status == 200
    assert asked["headers"]["x-kids-galaxy-role"] == "kid"


@pytest.mark.parametrize("card", ["cancelled", "too old", "of another room"])
def test_a_tablet_with_a_useless_card_hears_that_it_is_not_linked(room, card):
    port, cards = room
    assert ask(port, cards / card) == (403, {"detail": "tablet_removed"})


def test_the_answer_also_arrives_while_a_tablet_sends_a_planet(room):
    port, cards = room
    planet = b"p" * 3_000_000
    status, _ = ask(port, cards / "cancelled", "POST", "/api/upload", planet)
    assert status == 403


def test_a_new_link_does_not_help_when_the_computer_has_the_wrong_date(room):
    port, cards = room
    assert ask(port, cards / "from tomorrow") == (503, {"detail": "cards_cannot_be_checked"})


@BOTH_ROOMS
def test_a_new_link_does_not_help_when_the_cancel_list_is_too_old(tmp_path, gateway):
    card = tmp_path / "card"

    def prepare(certs: Path) -> None:
        link_tablet(certs, card, YEARS["good"])
        let_the_cancel_list_expire(certs)

    with real_gateway(tmp_path, gateway, prepare=prepare) as port:
        assert ask(port, card) == (503, {"detail": "cards_cannot_be_checked"})
