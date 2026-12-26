import asyncio
from provider import USAGE
from tutor_stream import stream_answer


def _reset():
    USAGE.update(generated=0, open_streams=0, billed_requests=[])


async def _read_then_leave(rid, n):
    gen = stream_answer(rid, "explain recursion")
    for _ in range(n):
        await gen.__anext__()
    await gen.aclose()                 # the learner closed the tab
    for _ in range(200):
        await asyncio.sleep(0)         # let any background work run


async def test_full_answer_still_streams():
    """A learner who reads to the end gets every token."""
    _reset()
    chunks = [c async for c in stream_answer("r1", "hi")]
    assert len(chunks) == 60 and chunks[0].startswith("data: "), len(chunks)


async def test_generation_stops_on_disconnect():
    """After the client leaves at token 5, the provider stops generating."""
    _reset()
    await _read_then_leave("r2", 5)
    assert USAGE["generated"] <= 8, f"provider generated {USAGE['generated']} tokens for a learner who left after 5"
