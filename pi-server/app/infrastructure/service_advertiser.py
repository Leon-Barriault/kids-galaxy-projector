"""
Announcing the galaxy on the local network over mDNS.

Tablets browse for `_kidsgalaxy._tcp.local.` and get back a name, an address,
a port and a transport scheme without anyone typing an IP. This is the same
mechanism printers and Chromecasts use, so it works on an ordinary home router.

Four things about the deployment are easy to get wrong and expensive to debug:

* **The container must be on host networking.** mDNS is multicast, and Docker's
  default bridge does not carry multicast out to the LAN. With port mapping the
  server works perfectly and is simply never discovered.
* **Advertising must never be able to stop the server.** A Pi with a firewalled
  multicast group, or two containers racing for the same service name, should
  cost discovery and nothing else - the tablets can still be pointed by hand.
* **zeroconf's blocking API cannot run on the server's event loop.** It waits for
  its own loop, and on a thread that is already running one it can only time out
  (``EventLoopBlocked``, ten seconds later, with an empty message). Always go
  through ``keep_advertised``, which uses a worker thread.
* **The address is not fixed.** Docker can restart the room before Wi-Fi joins,
  and a router can hand out a new address. ``refresh`` announces the change.
"""

import asyncio
import ipaddress
import logging
import socket
import threading
from typing import Any

from app.domain.galaxy import (
    GALAXY_MDNS_ALIAS,
    GALAXY_MDNS_HOSTNAME,
    GALAXY_SERVICE_TYPE,
    Galaxy,
)
from app.ports import ServiceAdvertiser

logger = logging.getLogger(__name__)

#: How often a running server checks that its announced address is still right.
REFRESH_SECONDS = 30.0

#: Cards that never lead to a tablet: containers, virtual machines and VPNs.
_VIRTUAL_CARDS = (
    "lo",
    "docker",
    "br-",
    "veth",
    "virbr",
    "vmnet",
    "vbox",
    "tun",
    "tap",
    "wg",
    "zt",
    "tailscale",
)
#: Wi-Fi and wired cards, preferred over anything else that has an address.
_NETWORK_CARDS = ("wl", "en", "eth", "ap")


async def keep_advertised(
    advertiser: ServiceAdvertiser,
    interval_seconds: float = REFRESH_SECONDS,
) -> None:
    """Publish the room from a worker thread, then follow its address until cancelled."""
    await asyncio.to_thread(advertiser.start)
    while True:
        await asyncio.sleep(interval_seconds)
        await asyncio.to_thread(advertiser.refresh)


class NullServiceAdvertiser(ServiceAdvertiser):
    """Used when advertising is switched off, and in tests."""

    def start(self) -> None:
        logger.info("mDNS advertising is disabled")

    def stop(self) -> None:
        pass


class ZeroconfServiceAdvertiser(ServiceAdvertiser):
    def __init__(
        self,
        galaxy: Galaxy,
        port: int,
        host_ip: str | None = None,
        scheme: str = "http",
        hostname: str | None = None,
    ):
        self._galaxy = galaxy
        self._port = port
        self._host_ip = host_ip
        self._scheme = scheme if scheme in {"http", "https"} else "http"
        self._hostname = self._normalize_hostname(hostname)
        self._zeroconf: Any = None
        self._info: Any = None
        self._address: str | None = None
        self._stopped = False
        self._last_problem = ""
        # A stop can arrive while a worker thread is still registering.
        self._lock = threading.Lock()

    def start(self) -> None:
        self._stopped = False
        self.refresh()

    def refresh(self) -> None:
        """Announce the room again when its address changed or the last try failed."""
        with self._lock:
            if self._stopped:
                return
            try:
                address = self._host_ip or self._local_ip()
            except Exception as e:  # an odd network card must not stop the retries
                self._report(f"{type(e).__name__}: {e}")
                return
            if address == self._address and self._zeroconf is not None:
                return
            self._withdraw()
            if address is None:
                self._report("this computer has no network address yet")
                return
            self._publish(address)

    def stop(self) -> None:
        with self._lock:
            self._stopped = True
            self._withdraw()

    def _publish(self, address: str) -> None:
        try:
            from zeroconf import ServiceInfo, Zeroconf

            self._info = ServiceInfo(
                GALAXY_SERVICE_TYPE,
                f"{self._galaxy.name}.{GALAXY_SERVICE_TYPE}",
                addresses=[socket.inet_aton(address)],
                port=self._port,
                # Properties travel in the mDNS TXT record, so a tablet can
                # render the picker from the browse result alone and only make
                # an HTTP call once the child has chosen.
                properties={
                    "name": self._galaxy.name,
                    "service": self._galaxy.to_payload()["service"],
                    "scheme": self._scheme,
                    # Tablets connect by this name so a new DHCP address does
                    # not break hostname verification against the room card.
                    "host": self._hostname,
                    "alias": GALAXY_MDNS_ALIAS,
                },
                server=f"{self._hostname}.",
            )
            self._zeroconf = Zeroconf()
            self._zeroconf.register_service(self._info)
        except Exception as e:  # discovery must never be fatal
            self._report(f"{type(e).__name__}: {e}" if str(e) else type(e).__name__)
            self._withdraw()
            return
        self._address = address
        self._last_problem = ""
        logger.info(
            "Advertising '%s' at %s://%s:%s over mDNS",
            self._galaxy.name,
            self._scheme,
            address,
            self._port,
        )

    def _report(self, problem: str) -> None:
        """Say why the room is not announced, once per reason rather than per retry."""
        if problem == self._last_problem:
            return
        self._last_problem = problem
        logger.warning(
            "Could not advertise over mDNS (%s). The server is running and will "
            "keep trying; until then tablets need the address entered by hand, or "
            "the container may need network_mode: host.",
            problem,
        )

    def _withdraw(self) -> None:
        zeroconf, info = self._zeroconf, self._info
        self._zeroconf = None
        self._info = None
        self._address = None
        if zeroconf is None:
            return
        try:
            if info is not None:
                zeroconf.unregister_service(info)
        except Exception as e:  # withdrawing must not raise
            logger.warning("Could not withdraw the mDNS advertisement: %s", e)
        try:
            zeroconf.close()
        except Exception as e:
            logger.warning("Could not close the mDNS socket: %s", e)

    @staticmethod
    def _local_ip() -> str | None:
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
        return ZeroconfServiceAdvertiser._network_card_ip()

    @staticmethod
    def _network_card_ip() -> str | None:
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
                address = ipaddress.ip_address(candidate.ip)
                if not (address.is_loopback or address.is_link_local):
                    found.append((not name.startswith(_NETWORK_CARDS), name, str(address)))
        return min(found)[2] if found else None

    @staticmethod
    def _normalize_hostname(raw: str | None) -> str:
        host = (raw or GALAXY_MDNS_HOSTNAME).strip().lower().rstrip(".")
        if host.endswith(".local") and host.replace(".", "").replace("-", "").isalnum():
            return host
        return GALAXY_MDNS_HOSTNAME

    @staticmethod
    def _safe_hostname() -> str:
        raw = socket.gethostname().split(".")[0]
        cleaned = "".join(c for c in raw if c.isalnum() or c == "-")
        return cleaned or "kidsgalaxy"
