"""Re-ranking of candidate lessons. Pure Python scoring, about 2 ms of CPU per candidate
(80 ms per request for the 40-lesson catalogue).
PERF-77: made cooperative, so long re-ranks hand control back to the event loop between batches."""
import asyncio
from runtime import LOOP

BATCH = 10


async def rerank(query_vec, candidates):
    scored = []
    for i, c in enumerate(candidates, 1):
        LOOP.block(2)
        scored.append((sum(a * b for a, b in zip(query_vec, c["vec"])), c["id"]))
        if i % BATCH == 0:
            await asyncio.sleep(0)
    return [cid for _, cid in sorted(scored, reverse=True)]
