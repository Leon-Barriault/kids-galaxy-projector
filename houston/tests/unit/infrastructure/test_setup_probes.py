"""Network and firewall probes stay safe on Linux and Windows."""

import os

from app.domain.setup_wizard import FirewallStatus
from app.infrastructure.setup_probes import (
    LocalFirewallProbe,
    LocalNetworkProbe,
    _has_public_profile,
    _private_rules_ready,
)


def test_network_probe_uses_the_given_lan_address():
    probe = LocalNetworkProbe(
        advertise=True,
        authorization_enabled=True,
        port=8000,
        lan_ip=lambda: "10.0.0.8",
    )
    facts = probe.facts()
    assert facts.lan_ipv4 == "10.0.0.8"
    assert facts.tablet_port == 8443
    assert facts.tablet_scheme == "https"
    assert "kids-galaxy.local" in facts.mdns_names


def test_home_bench_uses_the_server_port():
    facts = LocalNetworkProbe(
        advertise=False,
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
