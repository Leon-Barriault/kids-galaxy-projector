"""Rules for the link that gives a phone or a tablet one of the two apps.

The link is a plain one: a new phone does not know the certificate of this room,
so its browser could not open a secure page here. Nothing secret may therefore
travel over it. An app file that holds an ID card stays on the computer, and the
link opens one file only, for a few minutes.
"""

from __future__ import annotations

import secrets
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path

from app.domain.enrollment import TabletRole
from app.domain.errors import DomainError

LINK_LIFETIME = timedelta(minutes=10)
LINK_CODE_BYTES = 16

PACKAGES = {
    TabletRole.KID: "com.kidsgalaxy",
    TabletRole.MANAGER: "com.kidsgalaxy.manager",
}
DOWNLOAD_NAMES = {
    TabletRole.KID: "kids-galaxy.apk",
    TabletRole.MANAGER: "kids-galaxy-manager.apk",
}


class AppProblem(StrEnum):
    """Why an app cannot be shared from this computer."""

    MISSING = "missing"
    HOLDS_CARD = "holds_card"
    NOT_SIGNED = "not_signed"
    TEST_BUILD = "test_build"


class AppSharingError(DomainError):
    """No link can be opened now, and an adult can change that."""

    default_message_key = "app_no_address"


@dataclass(frozen=True)
class AppFile:
    """One app file, described by its own content and not by its name."""

    path: Path
    package: str
    version_name: str
    version_code: int
    size: int
    changed_at: float
    is_signed: bool
    is_test_build: bool
    holds_card: bool

    def problem(self, *, on_the_bench: bool = False) -> AppProblem | None:
        """The bench talks without cards, and only the test build can do that."""
        if self.holds_card:
            return AppProblem.HOLDS_CARD
        if not self.is_signed:
            return AppProblem.NOT_SIGNED
        if self.is_test_build and not on_the_bench:
            return AppProblem.TEST_BUILD
        return None


@dataclass(frozen=True)
class DownloadLink:
    """A door that closes by itself. Only the hash of its code is kept."""

    code_hash: str
    role: TabletRole
    app: AppFile
    closes_at: datetime
    downloads: int = 0

    def is_open(self, now: datetime) -> bool:
        return now < self.closes_at


def best_file(
    files: Iterable[AppFile], role: TabletRole, *, on_the_bench: bool = False
) -> AppFile | None:
    """The newest version of this app, and a file that may be shared before one that may not."""
    return max(
        (file for file in files if file.package == PACKAGES[role]),
        key=lambda file: (
            file.problem(on_the_bench=on_the_bench) is None,
            file.version_code,
            file.changed_at,
        ),
        default=None,
    )


def download_name(role: TabletRole) -> str:
    return DOWNLOAD_NAMES[role]


def new_link_code() -> str:
    """128 random bits, short enough for a QR code that a phone reads at once."""
    return secrets.token_urlsafe(LINK_CODE_BYTES)
