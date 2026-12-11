"""Relate connections owned by one thread each, for the servers (rxtwin.api and rxtwin.mcp_server).

A relate-db connection must be used and closed on the thread that opened it, and if it is left to the garbage
collector at interpreter exit, relate-db 1.6.0 panics (docs/upstream/relate-db-teardown-panic.md). `Owner` gives a
connection, and everything built on it, its own single worker thread; `NoQueue` spreads calls over several owners
and refuses a call at once when all are busy; `close_at_exit` closes them before Python stops its worker threads.
"""
from __future__ import annotations

import asyncio
import atexit
import concurrent.futures
import threading

BUSY = object()  # what NoQueue.run returns when every owner is busy


class Owner:
    """One worker thread that owns one Relate connection and everything built on it.

    `opener` runs on that thread and returns the state: a dict with the connection under "conn" and anything else
    built on it. `run(fn, *args)` calls fn(state, *args) on the thread."""

    def __init__(self, name: str, opener):
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix=name)
        self.state: dict = self.pool.submit(opener).result()
        self.closed = False

    async def run(self, fn, *args):
        return await asyncio.wrap_future(self.pool.submit(fn, self.state, *args))

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.pool.submit(lambda: self.state["conn"].close()).result()
        self.pool.shutdown(wait=True)


class NoQueue:
    """Owners that each take one call at a time. A call that finds every owner busy gets BUSY at once instead of
    waiting, so a caller never waits behind someone else's runaway read: the most a call takes is its own
    statement timeout."""

    def __init__(self, owners: list[Owner]):
        self.owners = owners
        self.free = list(owners)
        self.lock = threading.Lock()

    async def run(self, fn, *args):
        with self.lock:
            if not self.free:
                return BUSY
            owner = self.free.pop()

        def release(_):
            with self.lock:
                self.free.append(owner)
        # Released when the read ends in its thread, not when the request ends: a caller who hangs up does not
        # free an owner that is still running their read.
        future = owner.pool.submit(fn, owner.state, *args)
        future.add_done_callback(release)
        return await asyncio.wrap_future(future)

    def close(self):
        for owner in self.owners:
            owner.close()


def close_at_exit(shutdown) -> None:
    """Run `shutdown` before concurrent.futures stops its worker threads at exit. Plain atexit callbacks run after
    that, when an owner thread can no longer take work; threading._register_atexit callbacks run in reverse order
    of registration, so this one runs before the executor's own."""
    register = getattr(threading, "_register_atexit", None)
    (register or atexit.register)(shutdown)
