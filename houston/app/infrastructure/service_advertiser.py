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
* **The address and the name are not fixed.** Docker can restart the room before
  Wi-Fi joins, a router can hand out a new address, and an adult can give the room
  another name on the setup page. ``refresh`` announces the change.
"""

import asyncio
import logging
import socket
import threading
from collections.abc import Callable
from typing import Any

from app.domain.galaxy import (
    GALAXY_MDNS_ALIAS,
    GALAXY_MDNS_HOSTNAME,
    GALAXY_SERVICE_TYPE,
    Galaxy,
)
from app.infrastructure.lan_address import lan_address
from app.ports import ServiceAdvertiser

logger = logging.getLogger(__name__)

#: How often a running server checks that its announced address is still right.
REFRESH_SECONDS = 30.0
#: What mDNS allows for the name of one service.
_LABEL_BYTES = 63


async def keep_advertised(
    advertiser: ServiceAdvertiser,
    interval_seconds: float = REFRESH_SECONDS,
) -> None:
    """Publish the room from a worker thread, then follow its address until cancelled."""
    await asyncio.to_thread(advertiser.start)
    while True:
        await asyncio.sleep(interval_seconds)
        await asyncio.to_thread(advertiser.refresh)


def _service_label(name: str) -> str:
    """The name as the announcement carries it: 63 bytes at most, and never half a letter."""
    return name.encode("utf-8")[:_LABEL_BYTES].decode("utf-8", errors="ignore").rstrip()


class NullServiceAdvertiser(ServiceAdvertiser):
    """Used when advertising is switched off, and in tests."""

    def start(self) -> None:
        logger.info("mDNS advertising is disabled")

    def stop(self) -> None:
        pass


class ZeroconfServiceAdvertiser(ServiceAdvertiser):
    def __init__(
        self,
        galaxy: Callable[[], Galaxy],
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
        #: The address and the name that tablets see now.
        self._published: tuple[str, str] | None = None
        self._stopped = False
        self._last_problem = ""
        # A stop can arrive while a worker thread is still registering.
        self._lock = threading.Lock()

    @property
    def announced(self) -> bool:
        return self._published is not None

    def start(self) -> None:
        self._stopped = False
        self.refresh()

    def refresh(self) -> None:
        """Announce the room again when its address or its name changed, or the last try failed."""
        with self._lock:
            if self._stopped:
                return
            try:
                address = self._host_ip or self._local_ip()
            except Exception as e:  # an odd network card must not stop the retries
                self._report(f"{type(e).__name__}: {e}")
                return
            galaxy = self._galaxy()
            if self._published is not None and self._published == (address, galaxy.name):
                return
            self._withdraw()
            if address is None:
                self._report("this computer has no network address yet")
                return
            self._publish(address, galaxy)

    def stop(self) -> None:
        with self._lock:
            self._stopped = True
            self._withdraw()

    def _publish(self, address: str, galaxy: Galaxy) -> None:
        try:
            from zeroconf import ServiceInfo, Zeroconf

            self._info = ServiceInfo(
                GALAXY_SERVICE_TYPE,
                f"{_service_label(galaxy.name)}.{GALAXY_SERVICE_TYPE}",
                addresses=[socket.inet_aton(address)],
                port=self._port,
                # Properties travel in the mDNS TXT record, so a tablet can
                # render the picker from the browse result alone and only make
                # an HTTP call once the child has chosen.
                properties={
                    "name": galaxy.name,
                    "service": galaxy.to_payload()["service"],
                    "scheme": self._scheme,
                    # Tablets connect by this name so a new DHCP address does
                    # not break hostname verification against the room card.
                    "host": self._hostname,
                    "alias": GALAXY_MDNS_ALIAS,
                },
                server=f"{self._hostname}.",
            )
            self._zeroconf = Zeroconf()
            # Two rooms of one school may have the same name. Both can be found.
            self._zeroconf.register_service(self._info, allow_name_change=True)
        except Exception as e:  # discovery must never be fatal
            self._report(f"{type(e).__name__}: {e}" if str(e) else type(e).__name__)
            self._withdraw()
            return
        self._published = (address, galaxy.name)
        self._last_problem = ""
        logger.info(
            "Advertising '%s' at %s://%s:%s over mDNS",
            galaxy.name,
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
        self._published = None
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

    _local_ip = staticmethod(lan_address)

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
