import json
from llm import CLOCK
from tutor_stream import stream_response


async def _collect():
    CLOCK.now = 0.0
    headers, gen = stream_response("how do lists work?")
    return headers, [c async for c in gen]


async def test_sse_headers():
    """Response is text/event-stream with proxy buffering off."""
    headers, _ = await _collect()
    h = {k.lower(): v for k, v in headers.items()}
    assert h.get("content-type", "").startswith("text/event-stream"), headers
    assert h.get("x-accel-buffering", "").lower() == "no", "nginx will buffer the stream without X-Accel-Buffering: no"


async def test_sse_framing_and_done():
    """Every chunk is a 'data: ...' event and the stream ends with [DONE]."""
    _, chunks = await _collect()
    assert all(c.startswith("data: ") and c.endswith("\n\n") for c in chunks), repr(chunks[:2])
    assert chunks[-1].strip() == "data: [DONE]", repr(chunks[-1])


async def test_text_is_complete():
    """Joining the streamed tokens gives back the full answer."""
    _, chunks = await _collect()
    text = ""
    for c in chunks[:-1]:
        body = c[len("data: "):].strip()
        try:
            text += json.loads(body).get("token", "")
        except Exception:
            text += body
    assert "append" in text and "Slicing" in text, text[:80]
