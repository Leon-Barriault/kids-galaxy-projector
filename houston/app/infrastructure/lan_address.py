"""Find the address at which the tablets of the room reach this computer."""

import ipaddress
import socket

#: Cards that never lead to a tablet: containers, virtual machines and VPNs.
#: Linux gives them short names, Windows describes them.
_VIRTUAL_CARDS = (
    "lo",
    "docker",
    "br-",
    "veth",
    "virbr",
    "vmnet",
    "vmware",
    "vbox",
    "virtualbox",
    "hyper-v",
    "tun",
    "tap",
    "wg",
    "wireguard",
    "zt",
    "zerotier",
    "tailscale",
)
#: Wi-Fi and wired cards, preferred over anything else that has an address.
_NETWORK_CARDS = ("wl", "en", "eth", "ap")


def lan_address() -> str | None:
    """
    The address on the interface that reaches the LAN, or None without one.

    Opening a UDP socket to an outside address and reading back the local
    end picks the right interface without sending a packet. Resolving the
    hostname instead returns 127.0.0.1 on most Linux images, which would
    advertise a galaxy nobody can reach.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))  # TEST-NET-1, never routed
        address = probe.getsockname()[0]
        if not ipaddress.ip_address(address).is_loopback:
            return address
    except OSError:
        pass  # No default route: a room hotspot, or a switch with no router.
    finally:
        probe.close()
    return _network_card_address()


def _network_card_address() -> str | None:
    """An address on a real network card, for a LAN that leads nowhere else."""
    import ifaddr  # installed with zeroconf

    found = []
    for adapter in ifaddr.get_adapters():
        name = str(adapter.nice_name or adapter.name).lower()
        if name.startswith(_VIRTUAL_CARDS):
            continue
        for candidate in adapter.ips:
            if not candidate.is_IPv4:
                continue
            address = ipaddress.ip_address(str(candidate.ip))
            if not (address.is_loopback or address.is_link_local):
                found.append((not name.startswith(_NETWORK_CARDS), name, str(address)))
    return min(found)[2] if found else None
