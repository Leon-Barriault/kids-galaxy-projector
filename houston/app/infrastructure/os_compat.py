"""Cross-platform filesystem helpers for the server process.

POSIX keeps exclusive ``flock``, ``umask(0o077)``, and Unix secret modes.
Windows uses ``msvcrt.locking`` and degrades permission changes cleanly.
OpenSSL config files always receive forward-slash paths.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path, PurePath
from typing import IO, Any

_LOCK_RETRY_SECONDS = 0.05
_OPENSSL_MONTHS = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}


def openssl_config_path(path: PurePath | str) -> str:
    """Return a path OpenSSL config files can read on Windows and POSIX."""
    return Path(path).as_posix()


def openssl_index_stamp(enddate: str) -> str:
    """Turn OpenSSL ``notAfter`` text into ``YYMMDDHHMMSSZ`` without GNU date."""
    compact = " ".join((enddate or "").split())
    stamp, _, zone = compact.rpartition(" ")
    if not stamp or zone.upper() not in {"GMT", "UTC"}:
        raise RuntimeError("could not format certificate expiry")
    parts = stamp.split(" ")
    if len(parts) != 4 or parts[0] not in _OPENSSL_MONTHS:
        raise RuntimeError("could not format certificate expiry")
    month_name, day_text, clock, year_text = parts
    try:
        parsed = datetime(
            int(year_text),
            _OPENSSL_MONTHS[month_name],
            int(day_text),
            int(clock[0:2]),
            int(clock[3:5]),
            int(clock[6:8]),
        )
    except ValueError as error:
        raise RuntimeError("could not format certificate expiry") from error
    if len(clock) != 8 or clock[2:3] != ":" or clock[5:6] != ":":
        raise RuntimeError("could not format certificate expiry")
    return parsed.strftime("%y%m%d%H%M%SZ")


def lock_exclusive(handle: IO[Any]) -> None:
    """Take an exclusive lock on an open file, waiting until it is free."""
    if os.name == "nt":
        _lock_windows(handle)
        return
    import fcntl

    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)


def unlock_exclusive(handle: IO[Any]) -> None:
    """Release a lock taken by :func:`lock_exclusive`."""
    if os.name == "nt":
        _unlock_windows(handle)
        return
    import fcntl

    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def exclusive_file_lock(path: Path) -> Iterator[None]:
    """Create ``path`` if needed and hold an exclusive lock for the block."""
    lock_path = Path(path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+b") as lock_file:
        lock_exclusive(lock_file)
        try:
            yield
        finally:
            unlock_exclusive(lock_file)


@contextmanager
def private_creation_mask() -> Iterator[None]:
    """On POSIX, create files as owner-only. On Windows, leave ACLs unchanged."""
    if os.name == "nt":
        yield
        return
    previous = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(previous)


def restrict_owner_only(path: Path) -> None:
    """Make a secret readable by its owner. Windows keeps the call from crashing."""
    _chmod(Path(path), 0o600)


def restrict_world_readable(path: Path) -> None:
    """Make a public card readable. Windows keeps the call from crashing."""
    _chmod(Path(path), 0o644)


def _chmod(path: Path, mode: int) -> None:
    try:
        path.chmod(mode)
    except OSError:
        if os.name != "nt":
            raise


def _ensure_lock_byte(handle: IO[Any]) -> None:
    handle.seek(0, os.SEEK_END)
    if handle.tell() == 0:
        handle.write(b"\0")
        handle.flush()
    handle.seek(0)


def _lock_windows(handle: IO[Any]) -> None:
    import msvcrt

    _ensure_lock_byte(handle)
    while True:
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            return
        except OSError:
            time.sleep(_LOCK_RETRY_SECONDS)


def _unlock_windows(handle: IO[Any]) -> None:
    import msvcrt

    handle.seek(0)
    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
