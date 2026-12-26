import asyncio
from runtime import LOOP
import routes


async def test_requests_overlap():
    """Embedding calls for concurrent requests are in flight at the same time."""
    LOOP.reset()
    await asyncio.gather(*[routes.search(f"q{i}") for i in range(8)])
    assert LOOP.max_in_flight >= 4, f"max in flight {LOOP.max_in_flight}: requests ran one by one"


async def test_cpu_work_offloaded():
    """Re-ranking alone no longer blocks the loop (it runs in the pool)."""
    LOOP.reset()
    await routes.search("x")
    assert LOOP.blocked_ms == 0, f"{LOOP.blocked_ms} ms of loop lag per request"


async def test_health_unaffected():
    """/healthz answers while searches are running."""
    LOOP.reset()
    res = await asyncio.gather(routes.healthz(), *[routes.search("y") for _ in range(5)])
    assert res[0] == {"ok": True} and LOOP.blocked_ms == 0
