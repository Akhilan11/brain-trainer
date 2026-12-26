"""Sliding-window rate limits, in memory. One process is fine for the free tier; with several
instances, swap the store for Redis (same interface)."""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

LIMITS = {               # bucket: (requests, seconds)
    "auth": (10, 60),
    "grade": (20, 60),
    "ai": (30, 60),
    "generate": (6, 60),
    "write": (120, 60),
}


class RateLimiter:
    def __init__(self, limits=None):
        self.limits = dict(limits or LIMITS)
        self.hits: dict[tuple[str, str], deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, bucket: str, key: str):
        n, window = self.limits[bucket]
        now = time.monotonic()
        with self.lock:
            q = self.hits[(bucket, key)]
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= n:
                retry = int(window - (now - q[0])) + 1
                raise HTTPException(429, f"Too many requests. Try again in {retry} s.", headers={"Retry-After": str(retry)})
            q.append(now)


def client_key(request: Request, user=None) -> str:
    if user is not None:
        return f"u{user.id}"
    fwd = request.headers.get("x-forwarded-for", "")
    return "ip" + (fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?"))


def limit(request: Request, bucket: str, user=None):
    request.app.state.limiter.check(bucket, client_key(request, user))
