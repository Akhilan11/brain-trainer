from llm import CLOCK
from tutor_stream import stream_response


async def _collect():
    CLOCK.now = 0.0
    headers, gen = stream_response("how do lists work?")
    chunks, first_at = [], None
    async for c in gen:
        if first_at is None:
            first_at = CLOCK.now
        chunks.append(c)
    return headers, chunks, first_at


async def test_streams_many_chunks():
    """The answer arrives as many small chunks, not one blob."""
    _, chunks, _ = await _collect()
    assert len(chunks) > 5, f"only {len(chunks)} chunk(s) emitted"


async def test_time_to_first_token():
    """First chunk is sent in under 1 s (provider TTFT is 0.4 s)."""
    _, _, first = await _collect()
    assert first is not None and first < 1.0, f"first chunk at {first:.2f}s"
