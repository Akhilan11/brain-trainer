"""GET /v1/tutor/stream. Finance: tokens billed are 3.1x tokens delivered to learners.
SRE: provider connection pool (64) exhausted every evening at peak."""
import asyncio
from provider import open_stream, record_usage


async def stream_answer(request_id, prompt):
    upstream = open_stream(prompt)
    queue = asyncio.Queue()
    delivered = 0

    async def prefetch():            # read ahead so the client never waits on the provider
        async for tok in upstream:
            await queue.put(tok)
        await queue.put(None)

    asyncio.create_task(prefetch())
    while True:
        tok = await queue.get()
        if tok is None:
            break
        delivered += 1
        yield f"data: {tok}\n\n"
    record_usage(request_id, delivered)
