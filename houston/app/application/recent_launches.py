"""A tablet that lost the answer sends the same planet again. It must stay one planet."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta

from app.domain.planet import Planet


@dataclass
class _Launch:
    lock: threading.Lock = field(default_factory=threading.Lock)
    planet: Planet | None = None
    at: float | None = None


class RecentLaunches:
    """Lives in memory: after a restart a launch that is sent again is a new planet."""

    def __init__(
        self,
        # Only counts forward, like the cooldown: the computer may correct its date.
        clock: Callable[[], float] = time.monotonic,
        remember: timedelta = timedelta(minutes=2),
        most: int = 64,
    ):
        self._clock = clock
        self._remember = remember.total_seconds()
        self._most = most
        self._launches: dict[str, _Launch] = {}
        self._lock = threading.Lock()

    def once(
        self, key: str, launch: Callable[[], Planet], still_there: Callable[[str], bool]
    ) -> Planet:
        """The planet of this key. A second call waits for the first; other keys do not."""
        with self._lock:
            self._forget_old_ones()
            known = self._launches.setdefault(key, _Launch())
            while len(self._launches) > self._most:
                del self._launches[next(iter(self._launches))]
        with known.lock:
            if known.planet is None or not still_there(known.planet.id):
                known.planet = launch()
                known.at = self._clock()
            return known.planet

    def _forget_old_ones(self) -> None:
        since = self._clock() - self._remember
        self._launches = {
            key: launch
            for key, launch in self._launches.items()
            if launch.at is None or launch.at > since
        }
