"""GET /v1/tutor/stream  (Server-Sent Events). The web and mobile clients render tokens as they arrive."""
from llm import LLMClient

llm = LLMClient()


async def event_stream(prompt):
    answer = await llm.complete(prompt)
    yield answer


def stream_response(prompt):
    headers = {"Content-Type": "application/json"}
    return headers, event_stream(prompt)
