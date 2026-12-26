"""GET /v1/tutor/stream. Finance: tokens billed are 3.1x tokens delivered to learners.
SRE: provider connection pool (64) exhausted every evening at peak."""
from provider import open_stream, record_usage


async def stream_answer(request_id, prompt):
    upstream = open_stream(prompt)
    delivered = 0
    try:
        # Pull from the provider only as fast as the client reads: back-pressure, no orphan task.
        async for tok in upstream:
            delivered += 1
            yield f"data: {tok}\n\n"
    finally:
        # Runs on normal end AND when the client disconnects (GeneratorExit / CancelledError).
        await upstream.aclose()
        record_usage(request_id, delivered)
