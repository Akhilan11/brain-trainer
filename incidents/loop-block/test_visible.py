import asyncio
from runtime import LOOP
import routes


async def test_search_still_works():
    """Search returns five ranked lessons."""
    LOOP.reset()
    r = await routes.search("python loops")
    assert len(r["results"]) == 5, r


async def test_no_blocking_on_the_loop():
    """Under 10 concurrent searches the event loop is never blocked."""
    LOOP.reset()
    await asyncio.gather(*[routes.search(f"q{i}") for i in range(10)])
    assert LOOP.blocked_ms == 0, f"event loop blocked for {LOOP.blocked_ms} ms"
