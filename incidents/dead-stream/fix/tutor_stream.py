"""GET /v1/tutor/stream  (Server-Sent Events). The web and mobile clients render tokens as they arrive."""
import json
from llm import LLMClient

llm = LLMClient()


async def event_stream(prompt):
    # Forward each token the moment the provider yields it, framed as an SSE event.
    async for token in llm.stream(prompt):
        yield f"data: {json.dumps({'token': token})}\n\n"
    yield "data: [DONE]\n\n"


def stream_response(prompt):
    headers = {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",   # tell nginx not to buffer the response
    }
    return headers, event_stream(prompt)
