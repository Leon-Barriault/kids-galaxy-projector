"""Open, use and close the link that gives a phone or a tablet its app."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from math import ceil

from app.domain.app_sharing import (
    LINK_LIFETIME,
    AppFile,
    AppProblem,
    AppSharingError,
    DownloadLink,
    best_file,
    new_link_code,
)
from app.domain.enrollment import TabletRole, hash_token, tokens_match
from app.domain.errors import NotFoundError
from app.ports import AppShelf, NetworkProbe

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OpenedLink:
    """The only moment at which the address with its code exists."""

    url: str
    app: AppFile
    seconds_left: int


class AppSharing:
    """At most one open link for each app. They live in memory: a restart closes them."""

    def __init__(
        self,
        shelf: AppShelf,
        network: NetworkProbe,
        *,
        folder: str = "",
        on_the_bench: bool = False,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._shelf = shelf
        self._network = network
        self._folder = folder
        self._on_the_bench = on_the_bench
        self._clock = clock
        self._links: dict[TabletRole, DownloadLink] = {}
        self._lock = threading.Lock()

    def app_for(self, role: TabletRole) -> tuple[AppFile | None, AppSharingError | None]:
        """The app of this role, and why it cannot be shared if that is so."""
        app = best_file(self._shelf.files(), role, on_the_bench=self._on_the_bench)
        problem = (
            app.problem(on_the_bench=self._on_the_bench) if app is not None else AppProblem.MISSING
        )
        if problem is None:
            return app, None
        return app, AppSharingError(message_key=f"app_{problem}", folder=self._folder)

    def open(self, role_value: str) -> OpenedLink:
        role = _role(role_value)
        app, trouble = self.app_for(role)
        if trouble is not None or app is None:
            raise trouble or AppSharingError(message_key="app_missing", folder=self._folder)
        network = self._network.facts()
        if not network.lan_ipv4:
            raise AppSharingError(message_key="app_no_address")
        code = new_link_code()
        with self._lock:
            self._drop(role, "closed for a new one")
            self._links[role] = DownloadLink(
                code_hash=hash_token(code),
                role=role,
                app=app,
                closes_at=self._clock() + LINK_LIFETIME,
            )
        _tell(role, f"opened for {LINK_LIFETIME.seconds // 60} minutes")
        # The address and not the name: older tablets cannot look up kids-galaxy.local.
        return OpenedLink(
            url=f"http://{network.lan_ipv4}:{network.tablet_port}/get/{code}",
            app=app,
            seconds_left=LINK_LIFETIME.seconds,
        )

    def close(self, role_value: str) -> None:
        with self._lock:
            self._drop(_role(role_value), "closed by hand")

    def link_of(self, role: TabletRole) -> DownloadLink | None:
        with self._lock:
            self._close_the_old_ones()
            return self._links.get(role)

    def find(self, code: str) -> DownloadLink | None:
        """The open link that this code belongs to."""
        with self._lock:
            self._close_the_old_ones()
            return next(
                (link for link in self._links.values() if tokens_match(code, link.code_hash)), None
            )

    def count_download(self, code: str) -> None:
        link = self.find(code)
        if link is None:
            return
        with self._lock:
            downloads = link.downloads + 1
            self._links[link.role] = replace(link, downloads=downloads)
        _tell(link.role, f"downloaded, {downloads} time{'' if downloads == 1 else 's'} so far")

    def seconds_left(self, link: DownloadLink) -> int:
        return max(0, ceil((link.closes_at - self._clock()).total_seconds()))

    def _close_the_old_ones(self) -> None:
        now = self._clock()
        for link in list(self._links.values()):
            if not link.is_open(now):
                self._drop(link.role, "closed after its time")

    def _drop(self, role: TabletRole, why: str) -> None:
        if self._links.pop(role, None) is not None:
            _tell(role, why)


def _role(value: str) -> TabletRole:
    try:
        return TabletRole(value)
    except ValueError as error:
        raise NotFoundError(message_key="app_unknown") from error


def _tell(role: TabletRole, what: str) -> None:
    logger.info("App link (%s) %s", role.value, what)
