"""Open a link, use it, close it. The codes never appear anywhere else."""

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.application.app_sharing import AppSharing
from app.domain.app_sharing import AppFile, AppSharingError
from app.domain.enrollment import TabletRole
from app.domain.errors import NotFoundError
from app.domain.setup_wizard import NetworkFacts
from app.ports import AppShelf, NetworkProbe


def app_file(**changes) -> AppFile:
    facts = {
        "path": Path("any name.apk"),
        "package": "com.kidsgalaxy",
        "version_name": "1.2.0",
        "version_code": 3,
        "size": 14_000_000,
        "changed_at": 1.0,
        "is_signed": True,
        "is_test_build": False,
        "holds_card": False,
    }
    return AppFile(**{**facts, **changes})


class Shelf(AppShelf):
    def __init__(self, *files: AppFile):
        self.held = files

    def files(self) -> tuple[AppFile, ...]:
        return self.held


class Network(NetworkProbe):
    address: str | None = "192.168.0.52"

    def facts(self) -> NetworkFacts:
        return NetworkFacts(
            lan_ipv4=self.address,
            mdns_advertising=True,
            mdns_names=("kids-galaxy.local",),
            tablet_port=8443,
            tablet_scheme="https",
        )


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 29, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def pass_time(self, **time) -> None:
        self.now += timedelta(**time)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def sharing(clock) -> AppSharing:
    return AppSharing(
        Shelf(app_file(), app_file(package="com.kidsgalaxy.manager")), Network(), clock=clock
    )


def code_in(link) -> str:
    return link.url.rsplit("/", 1)[1]


def test_the_link_leads_to_this_computer_through_the_door_of_the_tablets(sharing):
    link = sharing.open("kid")
    # A plain address: a new phone does not know the certificate of this room.
    assert link.url.startswith("http://192.168.0.52:8443/get/")
    assert link.seconds_left == 600
    assert link.app.version_name == "1.2.0"


def test_the_code_opens_the_app_that_was_chosen(sharing):
    manager = sharing.open("manager")
    assert sharing.find(code_in(manager)).role is TabletRole.MANAGER
    assert sharing.find("some-other-code") is None
    assert sharing.find("") is None


def test_a_link_closes_after_ten_minutes(sharing, clock):
    code = code_in(sharing.open("kid"))
    clock.pass_time(minutes=9, seconds=59)
    assert sharing.find(code).app.package == "com.kidsgalaxy"
    clock.pass_time(seconds=1)
    assert sharing.find(code) is None
    assert sharing.link_of(TabletRole.KID) is None


def test_stop_closes_it_at_once_and_leaves_the_other_one_open(sharing):
    kid, manager = code_in(sharing.open("kid")), code_in(sharing.open("manager"))
    sharing.close("kid")
    assert sharing.find(kid) is None
    assert sharing.find(manager) is not None
    sharing.close("kid")  # Two adults may press the same button.


def test_a_new_link_closes_the_one_before_it(sharing):
    first, second = code_in(sharing.open("kid")), code_in(sharing.open("kid"))
    assert sharing.find(first) is None
    assert sharing.find(second) is not None


def test_downloads_are_counted(sharing):
    code = code_in(sharing.open("kid"))
    sharing.count_download(code)
    sharing.count_download(code)
    sharing.count_download("some-other-code")
    assert sharing.link_of(TabletRole.KID).downloads == 2


@pytest.mark.parametrize("role", ["projector", "", "KID"])
def test_only_the_two_apps_exist(sharing, role):
    for act in (sharing.open, sharing.close):
        with pytest.raises(NotFoundError):
            act(role)


def test_a_missing_app_is_explained(clock):
    sharing = AppSharing(Shelf(), Network(), clock=clock, folder="C:/KidsGalaxy/apps")
    with pytest.raises(AppSharingError, match="C:/KidsGalaxy/apps"):
        sharing.open("kid")


def test_an_app_with_a_card_never_leaves(clock):
    sharing = AppSharing(Shelf(app_file(holds_card=True)), Network(), clock=clock)
    with pytest.raises(AppSharingError) as refusal:
        sharing.open("kid")
    assert refusal.value.message_key == "app_holds_card"


def test_the_bench_shares_its_test_build(clock):
    shelf = Shelf(app_file(is_test_build=True))
    with pytest.raises(AppSharingError):
        AppSharing(shelf, Network(), clock=clock).open("kid")
    assert AppSharing(shelf, Network(), clock=clock, on_the_bench=True).open("kid").url


def test_no_link_without_an_address(sharing, clock):
    network = Network()
    network.address = None
    with pytest.raises(AppSharingError) as refusal:
        AppSharing(Shelf(app_file()), network, clock=clock).open("kid")
    assert refusal.value.message_key == "app_no_address"


def test_the_log_tells_the_story_without_the_code(sharing, clock, caplog):
    caplog.set_level(logging.INFO)
    first = code_in(sharing.open("kid"))
    sharing.count_download(first)
    sharing.close("kid")
    second = code_in(sharing.open("kid"))
    clock.pass_time(minutes=10)
    sharing.link_of(TabletRole.KID)
    lines = [record.getMessage() for record in caplog.records]
    assert [line.split("(kid)")[1].strip() for line in lines] == [
        "opened for 10 minutes",
        "downloaded, 1 time so far",
        "closed by hand",
        "opened for 10 minutes",
        "closed after its time",
    ]
    assert not any(code in line for line in lines for code in (first, second))
