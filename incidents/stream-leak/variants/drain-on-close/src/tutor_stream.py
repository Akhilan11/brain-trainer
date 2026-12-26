"""GET /v1/tutor/stream. Finance: tokens billed are 3.1x tokens delivered to learners.
SRE: provider connection pool (64) exhausted every evening at peak.
STRM-9 (last month) removed the prefetch task and records usage in finally; the numbers haven't moved."""
from provider import open_stream, record_usage


async def _release(upstream):
    """Hand the provider connection back to the pool. An HTTP/1.1 keep-alive connection
    can only be reused once its response body has been read to the end."""
    async for _ in upstream:
        pass


async def stream_answer(request_id, prompt):
    upstream = open_stream(prompt)
    delivered = 0
    try:
        async for tok in upstream:
            delivered += 1
            yield f"data: {tok}\n\n"
    finally:
        await _release(upstream)
        record_usage(request_id, delivered)
