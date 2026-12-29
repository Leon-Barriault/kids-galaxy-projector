"""
Infrastructure: mDNS advertising.

Registering a real service would bind a multicast socket and make the suite
depend on the network, so the zeroconf library is faked. What is worth pinning
is the contract that keeps a Pi serving planets when discovery goes wrong.
"""

import asyncio
import logging
import socket
import sys
import types

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.domain.galaxy import GALAXY_SERVICE_TYPE, Galaxy
from app.factory import create_app
from app.infrastructure.lan_address import lan_address
from app.infrastructure.service_advertiser import (
    NullServiceAdvertiser,
    ZeroconfServiceAdvertiser,
    keep_advertised,
)


class EventLoopBlocked(Exception):
    """What the real library raises, after about ten seconds and with no text."""


def refuse_inside_an_event_loop():
    """zeroconf's blocking calls time out when their thread already runs a loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    raise EventLoopBlocked


class FakeZeroconf:
    instances: list["FakeZeroconf"] = []

    def __init__(self):
        refuse_inside_an_event_loop()
        self.registered = []
        self.unregistered = []
        self.closed = False
        FakeZeroconf.instances.append(self)

    def register_service(self, info, *, allow_name_change=False):
        refuse_inside_an_event_loop()
        assert allow_name_change, "a second room with the same name would stay invisible"
        self.registered.append(info)

    def unregister_service(self, info):
        self.unregistered.append(info)

    def close(self):
        self.closed = True


class FakeServiceInfo:
    def __init__(
        self,
        type_,
        name,
        addresses=None,
        port=None,
        properties=None,
        server=None,
    ):
        self.type = type_
        self.name = name
        self.addresses = addresses
        self.port = port
        self.properties = properties
        self.server = server


@pytest.fixture
def fake_zeroconf(monkeypatch):
    FakeZeroconf.instances = []
    module = types.ModuleType("zeroconf")
    module.Zeroconf = FakeZeroconf
    module.ServiceInfo = FakeServiceInfo
    monkeypatch.setitem(sys.modules, "zeroconf", module)
    return module


class TestAdvertising:
    def test_registers_under_the_galaxy_name(self, fake_zeroconf):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(name="Playroom"), 8000, "10.0.0.5")
        advertiser.start()

        info = FakeZeroconf.instances[0].registered[0]
        assert info.type == GALAXY_SERVICE_TYPE
        assert info.name.startswith("Playroom.")
        assert info.port == 8000

    def test_carries_connection_metadata_in_the_txt_record(self, fake_zeroconf):
        """A tablet can build the picker without probing every discovered Pi."""
        ZeroconfServiceAdvertiser(
            lambda: Galaxy(name="Attic"),
            8443,
            "10.0.0.5",
            scheme="https",
        ).start()

        properties = FakeZeroconf.instances[0].registered[0].properties
        assert properties["name"] == "Attic"
        assert properties["service"] == "kids-galaxy-projector"
        assert properties["scheme"] == "https"
        assert properties["host"] == "kids-galaxy.local"
        assert properties["alias"] == "galaxy.local"

    def test_advertises_the_stable_local_hostname(self, fake_zeroconf):
        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443, "10.0.0.5", scheme="https").start()

        info = FakeZeroconf.instances[0].registered[0]
        assert info.server == "kids-galaxy.local."
        assert info.properties["host"] == "kids-galaxy.local"

    def test_custom_advertise_host_is_kept_when_it_is_a_local_name(self, fake_zeroconf):
        ZeroconfServiceAdvertiser(
            lambda: Galaxy(),
            8443,
            "10.0.0.5",
            scheme="https",
            hostname="galaxy.local",
        ).start()

        info = FakeZeroconf.instances[0].registered[0]
        assert info.server == "galaxy.local."
        assert info.properties["host"] == "galaxy.local"

    def test_unsafe_advertise_host_falls_back_to_the_room_name(self, fake_zeroconf):
        ZeroconfServiceAdvertiser(
            lambda: Galaxy(),
            8443,
            "10.0.0.5",
            hostname="evil.example",
        ).start()

        assert FakeZeroconf.instances[0].registered[0].properties["host"] == "kids-galaxy.local"

    def test_unknown_scheme_falls_back_to_http(self, fake_zeroconf):
        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "10.0.0.5", scheme="gopher").start()

        properties = FakeZeroconf.instances[0].registered[0].properties
        assert properties["scheme"] == "http"

    def test_uses_the_address_it_was_given(self, fake_zeroconf):
        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "192.168.1.40").start()
        addresses = FakeZeroconf.instances[0].registered[0].addresses
        assert addresses == [socket.inet_aton("192.168.1.40")]

    def test_withdraws_on_stop(self, fake_zeroconf):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "10.0.0.5")
        advertiser.start()
        advertiser.stop()

        instance = FakeZeroconf.instances[0]
        assert instance.unregistered and instance.closed


def advertised_addresses():
    """The address of each announcement still standing, oldest first."""
    return [
        socket.inet_ntoa(info.addresses[0])
        for instance in FakeZeroconf.instances
        if not instance.closed
        for info in instance.registered
    ]


class TestInsideTheRunningServer:
    """
    The announcement used to run on the server's event loop. zeroconf cannot
    work there: it froze the start for ten seconds, failed, and logged a warning
    with no reason. Every unit test passed, because none of them had a loop.
    """

    def test_a_running_server_really_advertises(self, fake_zeroconf, tmp_path, monkeypatch):
        monkeypatch.setattr(
            ZeroconfServiceAdvertiser, "_local_ip", staticmethod(lambda: "10.0.0.5")
        )
        settings = Settings(
            upload_dir=tmp_path / "uploads",
            state_dir=tmp_path / "state",
            static_dir=tmp_path / "static",
            authorization_enabled=False,
            advertise=True,
            advertise_scheme="https",
            port=8443,
        )
        with TestClient(create_app(settings)) as client:
            assert client.get("/health").status_code == 200
            deadline = 200
            while not advertised_addresses() and deadline:
                client.get("/health")
                deadline -= 1
            assert advertised_addresses() == ["10.0.0.5"]
        assert FakeZeroconf.instances[0].closed

    async def test_keeps_following_the_address(self, fake_zeroconf, monkeypatch):
        address = ["192.168.0.52"]
        monkeypatch.setattr(
            ZeroconfServiceAdvertiser, "_local_ip", staticmethod(lambda: address[0])
        )
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443, scheme="https")
        task = asyncio.create_task(keep_advertised(advertiser, interval_seconds=0.01))
        try:
            for wanted in ("192.168.0.52", "192.168.0.77"):
                address[0] = wanted
                async with asyncio.timeout(5):
                    while advertised_addresses() != [wanted]:
                        await asyncio.sleep(0.01)
        finally:
            task.cancel()


class TestFollowingTheNetwork:
    @pytest.fixture
    def address(self, monkeypatch):
        current = ["192.168.0.52"]
        monkeypatch.setattr(
            ZeroconfServiceAdvertiser, "_local_ip", staticmethod(lambda: current[0])
        )
        return current

    def test_a_new_router_address_is_announced(self, fake_zeroconf, address):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        advertiser.start()
        address[0] = "192.168.0.77"
        advertiser.refresh()

        assert advertised_addresses() == ["192.168.0.77"]
        assert FakeZeroconf.instances[0].unregistered, "the old address was not withdrawn"

    def test_an_unchanged_address_is_left_alone(self, fake_zeroconf, address):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        advertiser.start()
        advertiser.refresh()
        assert len(FakeZeroconf.instances) == 1

    def test_a_new_name_is_announced(self, fake_zeroconf, address):
        """The adult types the name of the room on the setup page, while the room is open."""
        name = ["Kids Galaxy"]
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(name=name[0]), 8443)
        advertiser.start()
        name[0] = "Salle Nord"
        advertiser.refresh()

        standing = [instance for instance in FakeZeroconf.instances if not instance.closed]
        assert [info.properties["name"] for i in standing for info in i.registered] == [
            "Salle Nord"
        ]
        assert FakeZeroconf.instances[0].unregistered, "the old name was not withdrawn"

    def test_it_knows_whether_the_room_can_be_found(self, fake_zeroconf, address):
        address[0] = None
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        advertiser.start()
        assert advertiser.announced is False
        address[0] = "192.168.0.52"
        advertiser.refresh()
        assert advertiser.announced is True
        advertiser.stop()
        assert advertiser.announced is False

    def test_a_long_name_with_accents_fits_in_the_announcement(self, fake_zeroconf, address):
        """The limit counts bytes, and an accented letter takes two."""
        name = "É" * 63
        ZeroconfServiceAdvertiser(lambda: Galaxy(name=name), 8443).start()
        info = FakeZeroconf.instances[0].registered[0]
        label = info.name.removesuffix(f".{GALAXY_SERVICE_TYPE}")
        assert label == "É" * 31
        assert info.properties["name"] == name

    def test_nothing_is_announced_until_the_network_is_up(self, fake_zeroconf, address):
        """Docker restarts the room before Wi-Fi joins. 127.0.0.1 is the tablet itself."""
        address[0] = None
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        advertiser.start()
        assert advertised_addresses() == []
        address[0] = "192.168.0.52"
        advertiser.refresh()
        assert advertised_addresses() == ["192.168.0.52"]

    def test_a_failed_announcement_is_tried_again_without_flooding_the_log(
        self, fake_zeroconf, address, caplog
    ):
        working = fake_zeroconf.Zeroconf

        def blocked():
            raise OSError("multicast blocked")

        fake_zeroconf.Zeroconf = blocked
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        with caplog.at_level(logging.WARNING):
            advertiser.start()
            advertiser.refresh()
            advertiser.refresh()
        assert len(caplog.records) == 1
        assert "OSError: multicast blocked" in caplog.text
        fake_zeroconf.Zeroconf = working
        advertiser.refresh()
        assert advertised_addresses() == ["192.168.0.52"]

    def test_a_late_refresh_does_not_undo_a_stop(self, fake_zeroconf, address):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8443)
        advertiser.start()
        advertiser.stop()
        advertiser.refresh()
        assert advertised_addresses() == []


class TestFindingTheLanAddress:
    """A room hotspot has no default route, so the usual probe finds nothing."""

    @staticmethod
    def adapters(*pairs):
        return [
            types.SimpleNamespace(
                name=name,
                nice_name=name,
                ips=[types.SimpleNamespace(ip=ip, is_IPv4=isinstance(ip, str))],
            )
            for name, ip in pairs
        ]

    @pytest.fixture
    def no_default_route(self, monkeypatch):
        class Unreachable:
            def __init__(self, *_args):
                pass

            def connect(self, _address):
                raise OSError("Network is unreachable")

            def close(self):
                pass

        monkeypatch.setattr("app.infrastructure.service_advertiser.socket.socket", Unreachable)

    @pytest.mark.parametrize(
        ("found", "expected"),
        [
            ([("lo", "127.0.0.1"), ("wlp2s0", "10.42.0.1")], "10.42.0.1"),
            (
                [("docker0", "172.17.0.1"), ("br-1a2b", "172.18.0.1"), ("eth0", "10.0.0.9")],
                "10.0.0.9",
            ),
            ([("usb0", "192.168.42.10"), ("wlan0", "10.42.0.1")], "10.42.0.1"),
            (
                [
                    ("Hyper-V Virtual Ethernet Adapter", "172.29.0.1"),
                    ("Microsoft Wi-Fi Direct Virtual Adapter", "192.168.137.1"),
                    ("VMware Virtual Ethernet Adapter for VMnet8", "192.168.8.1"),
                ],
                "192.168.137.1",
            ),
            ([("wlan0", "169.254.7.7"), ("lo", "127.0.0.1")], None),
            ([("eth0", ("fe80::1", 0, 2))], None),
            ([], None),
        ],
    )
    def test_picks_a_real_network_card(self, no_default_route, monkeypatch, found, expected):
        fake = types.SimpleNamespace(get_adapters=lambda: self.adapters(*found))
        monkeypatch.setitem(sys.modules, "ifaddr", fake)
        assert lan_address() == expected


class TestFailureIsNotFatal:
    """
    The rule this whole class exists for: a Pi that cannot advertise must still
    serve planets. Multicast is blocked more often than not - a bridged Docker
    network alone is enough - and a projector that refuses to start because
    nobody can discover it would be a far worse failure than one nobody
    discovers.
    """

    def test_a_broken_zeroconf_does_not_raise(self, monkeypatch):
        broken = types.ModuleType("zeroconf")

        def explode(*_args, **_kwargs):
            raise OSError("multicast blocked")

        broken.Zeroconf = explode
        broken.ServiceInfo = explode
        monkeypatch.setitem(sys.modules, "zeroconf", broken)

        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "10.0.0.5").start()  # no raise

    def test_a_missing_library_does_not_raise(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "zeroconf", None)
        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "10.0.0.5").start()  # no raise

    def test_stopping_something_that_never_started_does_not_raise(self):
        ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000).stop()  # no raise

    def test_a_failure_during_withdrawal_does_not_raise(self, fake_zeroconf):
        advertiser = ZeroconfServiceAdvertiser(lambda: Galaxy(), 8000, "10.0.0.5")
        advertiser.start()

        def explode(_info):
            raise OSError("gone")

        FakeZeroconf.instances[0].unregister_service = explode
        advertiser.stop()  # no raise


class TestNullAdvertiser:
    def test_does_nothing_quietly(self):
        advertiser = NullServiceAdvertiser()
        advertiser.start()
        assert advertiser.announced is False
        advertiser.stop()
