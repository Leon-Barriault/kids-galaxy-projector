"""Network and firewall probes stay safe on Linux and Windows."""

import os
import threading

from app.domain.setup_wizard import FirewallFacts, FirewallStatus
from app.infrastructure.setup_probes import (
    LocalFirewallProbe,
    LocalNetworkProbe,
    Remembered,
    RememberedFirewall,
    _has_public_profile,
    _private_rules_ready,
)


def test_network_probe_uses_the_given_lan_address():
    probe = LocalNetworkProbe(
        announced=lambda: True,
        authorization_enabled=True,
        port=8000,
        lan_ip=lambda: "10.0.0.8",
    )
    facts = probe.facts()
    assert facts.lan_ipv4 == "10.0.0.8"
    assert facts.tablet_port == 8443
    assert facts.tablet_scheme == "https"
    assert facts.mdns_advertising is True
    # galaxy.local is only a word in the announcement. No computer answers to it.
    assert facts.mdns_names == ("kids-galaxy.local",)


def test_the_page_says_when_the_room_is_not_announced():
    """Switched on is not enough: a blocked port or a full network keeps a room invisible."""
    announced = [False]
    probe = LocalNetworkProbe(
        announced=lambda: announced[0], authorization_enabled=True, port=8000, lan_ip=lambda: None
    )
    assert probe.facts().mdns_advertising is False
    announced[0] = True
    assert probe.facts().mdns_advertising is True


def test_home_bench_uses_the_server_port():
    facts = LocalNetworkProbe(
        announced=lambda: False,
        authorization_enabled=False,
        port=8000,
        lan_ip=lambda: None,
    ).facts()
    assert facts.lan_ipv4 is None
    assert facts.tablet_port == 8000
    assert facts.tablet_scheme == "http"
    assert facts.mdns_advertising is False


def test_firewall_probe_does_not_crash_off_windows():
    facts = LocalFirewallProbe().facts()
    if os.name != "nt":
        assert facts.status is FirewallStatus.NOT_WINDOWS
    else:
        assert facts.status in set(FirewallStatus)


def test_public_profile_is_detected():
    assert _has_public_profile([{"NetworkCategory": "Public", "IPv4Connectivity": "Internet"}])
    assert not _has_public_profile([{"NetworkCategory": "Private", "IPv4Connectivity": "Internet"}])


def test_powershell_51_integer_enums_are_understood():
    # Windows PowerShell 5.1 ConvertTo-Json writes enums as ints:
    # NetworkCategory Public=0, Private=1; IPv4Connectivity Internet=4.
    assert _has_public_profile([{"NetworkCategory": 0, "IPv4Connectivity": 4}])
    assert not _has_public_profile([{"NetworkCategory": 1, "IPv4Connectivity": 4}])
    assert not _has_public_profile([{"NetworkCategory": 0, "IPv4Connectivity": 0}])


def test_private_rules_must_allow_both_ports():
    ready = [
        {
            "Name": "KidsGalaxy-TabletDoor",
            "Enabled": "True",
            "Profile": "Private",
            "Action": "Allow",
        },
        {
            "Name": "KidsGalaxy-FindRoom",
            "Enabled": "True",
            "Profile": "Private",
            "Action": "Allow",
        },
    ]
    assert _private_rules_ready(ready)
    assert not _private_rules_ready(ready[:1])


def test_powershell_51_firewall_rule_integers_are_ready():
    # Enabled True=1, Profile Private=2, Action Allow=2.
    ready = [
        {
            "Name": "KidsGalaxy-TabletDoor",
            "Enabled": 1,
            "Profile": 2,
            "Action": 2,
        },
        {
            "Name": "KidsGalaxy-FindRoom",
            "Enabled": 1,
            "Profile": 2,
            "Action": 2,
        },
    ]
    assert _private_rules_ready(ready)


class SlowAnswer:
    """Windows needs a second or two to tell about its firewall."""

    def __init__(self):
        self.asked = 0
        self.free = threading.Event()
        self.free.set()

    def __call__(self):
        self.free.wait(5)
        self.asked += 1
        return self.asked


def test_a_slow_question_is_asked_once_for_a_while():
    now = [0.0]
    look = SlowAnswer()
    remembered = Remembered(look, fresh_for=lambda _answer: 20, now=lambda: now[0])
    assert [remembered(), remembered()] == [1, 1]
    now[0] = 19.0
    assert remembered() == 1
    assert look.asked == 1


def test_an_old_answer_is_given_at_once_while_a_new_one_is_fetched():
    now = [0.0]
    look = SlowAnswer()
    remembered = Remembered(look, fresh_for=lambda _answer: 20, now=lambda: now[0])
    remembered()
    look.free.clear()
    now[0] = 21.0
    assert [remembered(), remembered()] == [1, 1]
    look.free.set()
    for _ in range(500):
        if remembered() == 2:
            break
        threading.Event().wait(0.01)
    assert remembered() == 2
    assert look.asked == 2


def test_a_question_that_fails_is_asked_again():
    now = [0.0]
    answers = iter([1, OSError("busy"), 3])

    def look():
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    remembered = Remembered(
        look, fresh_for=lambda _answer: 20, now=lambda: now[0], in_background=lambda go: go()
    )
    assert remembered() == 1
    now[0] = 21.0
    assert remembered() == 1
    now[0] = 42.0
    remembered()
    assert remembered() == 3


def test_a_repaired_firewall_is_noticed_within_seconds():
    """An adult sets the network to Private and looks at the page. In order, it rests longer."""
    now = [0.0]
    asked = []

    class Probe:
        status = FirewallStatus.PUBLIC_NETWORK

        def facts(self):
            asked.append(now[0])
            return FirewallFacts(self.status)

    probe = Probe()
    remembered = RememberedFirewall(probe, now=lambda: now[0])
    assert remembered.facts().status is FirewallStatus.PUBLIC_NETWORK
    probe.status = FirewallStatus.PRIVATE_READY
    now[0] = 5.0
    remembered.facts()
    for _ in range(500):
        if remembered.facts().status is FirewallStatus.PRIVATE_READY:
            break
        threading.Event().wait(0.01)
    assert remembered.facts().status is FirewallStatus.PRIVATE_READY
    now[0] = 30.0
    remembered.facts()
    assert asked == [0.0, 5.0]
