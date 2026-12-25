"""The public demo's limits (CALCULATOR_DEMO=1), so an anonymous visitor can't fill its disk, run it out of memory or
keep its one CPU busy: a smaller request size, a request rate per client on the routes that calculate, save or export
(and its own for the live preview),
at most a few heavy jobs at a time, a cap on the saved results it keeps and on the row warnings one stores, and
bounds on the settings a one-run change may set. None of them applies with the demo off.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict, deque
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass(frozen=True)
class DemoLimits:
    body_bytes: int = 2_000_000  # a request; the sample cabinet's list is about 23 KB
    runs_per_visitor: int = 50  # saved results kept per visitor, newest first
    runs_total: int = 5_000  # saved results kept on the demo, newest first; last inputs follow them out
    requests_per_minute: int = 60  # per client, on the routes that calculate and save, or export
    previews_per_minute: int = 300  # per client, the live preview's own budget (it fires as the person types)
    row_warnings: int = 200  # row warnings a result stores; the rest are counted in one line
    heavy_jobs: int = 2  # wire lists read and calculated, PDF and XLSX exports, at the same time
    distinct_codes: int = 500  # different gauges, and different terminal codes, in one wire list
    last_list_bytes: int = 200_000  # a wire list kept with a visitor's last inputs; a longer one is left out


class RateLimiter:
    """At most ``limit`` requests per ``window`` seconds for each client. The table drops a client once its last
    request is older than the window, and never holds more than ``max_clients`` (the longest idle go first)."""

    def __init__(self, limit: int, window: float = 60.0, max_clients: int = 4096, clock=time.monotonic) -> None:
        self.limit, self.window, self.max_clients, self.clock = limit, window, max_clients, clock
        self.hits: OrderedDict[str, deque] = OrderedDict()  # by last request, oldest first
        self.lock = threading.Lock()

    def allow(self, client: str) -> bool:
        now = self.clock()
        start = now - self.window
        with self.lock:
            while self.hits:
                oldest = next(iter(self.hits.values()))
                if oldest and oldest[-1] > start:
                    break
                self.hits.popitem(last=False)
            times = self.hits.pop(client, None) or deque(maxlen=self.limit)
            while times and times[0] <= start:
                times.popleft()
            allowed = len(times) < self.limit
            if allowed:
                times.append(now)
            self.hits[client] = times
            while len(self.hits) > self.max_clients:
                self.hits.popitem(last=False)
            return allowed


def client_of(scope) -> str:
    """Who is asking: the last address in X-Forwarded-For, which the host's proxy appends (any earlier one is what the
    client itself sent), else the socket's own address."""
    forwarded = b",".join(v for k, v in scope.get("headers", []) if k == b"x-forwarded-for").decode("latin-1")
    last = forwarded.rsplit(",", 1)[-1].strip()
    if last:
        return last
    client = scope.get("client")
    return client[0] if client else ""


class HeavyJobs:
    """At most ``n`` heavy jobs at once on the demo; the next one waits its turn. With the demo off, no limit."""

    def __init__(self, n: int | None) -> None:
        self.gate = threading.BoundedSemaphore(n) if n else None

    @contextmanager
    def one(self):
        if self.gate is None:
            yield
        else:
            with self.gate:
                yield
