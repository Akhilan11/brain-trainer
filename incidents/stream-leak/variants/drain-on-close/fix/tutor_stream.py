"""GET /v1/tutor/stream. Finance: tokens billed are 3.1x tokens delivered to learners.
SRE: provider connection pool (64) exhausted every evening at peak.
STRM-9 (last month) removed the prefetch task and records usage in finally; the numbers haven't moved."""
from provider import open_stream, record_usage


async def stream_answer(request_id, prompt):
    upstream = open_stream(prompt)
    delivered = 0
    try:
        async for tok in upstream:
            delivered += 1
            yield f"data: {tok}\n\n"
    finally:
        # Close, don't drain: reading to the end makes the provider finish (and bill) the whole answer
        # and holds the connection for the full generation. A closed stream frees its slot at once.
        await upstream.aclose()
        record_usage(request_id, delivered)
