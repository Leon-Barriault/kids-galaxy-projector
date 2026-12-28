"""Run synchronous work off the event loop."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from starlette.concurrency import run_in_threadpool


async def run_blocking[T](func: Callable[..., T], /, *args: object, **kwargs: object) -> T:
    """Await a blocking callable in Starlette's worker thread pool."""
    if kwargs:
        return await run_in_threadpool(partial(func, *args, **kwargs))
    return await run_in_threadpool(func, *args)
