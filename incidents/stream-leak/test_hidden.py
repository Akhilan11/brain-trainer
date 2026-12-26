import asyncio
from provider import USAGE
from tutor_stream import stream_answer


def _reset():
    USAGE.update(generated=0, open_streams=0, billed_requests=[])


async def _read_then_leave(rid, n):
    gen = stream_answer(rid, "x")
    for _ in range(n):
        await gen.__anext__()
    await gen.aclose()
    for _ in range(200):
        await asyncio.sleep(0)


async def test_connections_released():
    """Abandoned streams give their provider connection back."""
    _reset()
    await asyncio.gather(*[_read_then_leave(f"r{i}", 3) for i in range(10)])
    assert USAGE["open_streams"] == 0, f"{USAGE['open_streams']} provider streams still open"


async def test_usage_recorded_on_disconnect():
    """Partial answers are still recorded for billing and analytics."""
    _reset()
    await _read_then_leave("r9", 4)
    rec = dict(USAGE["billed_requests"])
    assert rec.get("r9") in (4, 5), f"usage records: {USAGE['billed_requests']}"


async def test_normal_end_closes_and_records():
    """A completed stream is closed and records 60 tokens."""
    _reset()
    [c async for c in stream_answer("rA", "x")]
    assert USAGE["open_streams"] == 0 and dict(USAGE["billed_requests"]).get("rA") == 60, USAGE
