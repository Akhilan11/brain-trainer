import asyncio
from driver import SERVER
import app


def _reset():
    SERVER.update(connections=0, clients_created=0, refused=0)


async def test_peak_traffic_stays_under_limit():
    """300 concurrent lesson requests succeed and use far fewer than 500 connections."""
    _reset()
    await app.startup()
    res = await asyncio.gather(*[app.get_lesson(f"l{i}") for i in range(300)], return_exceptions=True)
    errors = [r for r in res if isinstance(r, Exception)]
    assert not errors, f"{len(errors)} requests failed: {errors[0]!r}"
    assert SERVER["connections"] <= 100, f"{SERVER['connections']} connections open"
    await app.shutdown()
