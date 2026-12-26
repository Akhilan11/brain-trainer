"""Clocks (platform team, read-only). Services take a clock so tests can freeze time."""
import time


class SystemClock:
    def now(self):
        return time.time()


class FrozenClock:
    """A clock that only moves when told to. Times are Unix timestamps (UTC seconds)."""

    def __init__(self, ts=1_767_225_600.0):        # 2026-01-01 00:00 UTC
        self._ts = float(ts)

    def now(self):
        return self._ts

    def set(self, ts):
        self._ts = float(ts)

    def advance(self, seconds=0, minutes=0, hours=0, days=0):
        self._ts += seconds + 60 * minutes + 3600 * hours + 86400 * days
        return self._ts
