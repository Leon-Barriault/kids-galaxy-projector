from app.domain.enrollment import normalize_serial
from app.domain.room_host import is_loopback_host, tablet_facing_host


def test_loopback_hosts_are_rejected():
    assert is_loopback_host("127.0.0.1")
    assert is_loopback_host("localhost")
    assert is_loopback_host("::1")
    assert not is_loopback_host("kids-galaxy.local")


def test_tablet_facing_host_never_returns_loopback():
    host = tablet_facing_host("127.0.0.1")
    assert host not in {"127.0.0.1", "localhost", "::1"}
    assert tablet_facing_host("kids-galaxy.local") == "kids-galaxy.local"


def test_serial_normalization():
    assert normalize_serial("00ab") == "AB"
    assert normalize_serial("serial=00") == "0"
