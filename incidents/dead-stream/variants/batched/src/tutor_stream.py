"""GET /v1/tutor/stream  (Server-Sent Events). The web and mobile clients render tokens as they arrive."""
from llm import LLMClient

llm = LLMClient()
FLUSH_BYTES = 4096   # PERF-301: fewer, bigger socket writes


async def event_stream(prompt):
    buf = []
    async for token in llm.stream(prompt):
        buf.append(token)
        if sum(len(t) for t in buf) >= FLUSH_BYTES:
            yield "".join(buf)
            buf = []
    if buf:
        yield "".join(buf)


def stream_response(prompt):
    headers = {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"}
    return headers, event_stream(prompt)
