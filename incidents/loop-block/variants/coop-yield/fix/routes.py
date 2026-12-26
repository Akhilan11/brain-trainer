"""FastAPI routes for lesson search. After moving to async FastAPI workers, p99 for EVERY
route (even /healthz) jumped from 90 ms to 2.4 s under load.
PERF-77 (async embedding client, cooperative re-ranking) brought it down, but it is still far above 90 ms."""
from clients import AsyncEmbeddingClient
from ranking import rerank
from runtime import run_in_pool

client = AsyncEmbeddingClient()
LESSONS = [{"id": f"lesson-{i}", "vec": [((i * 7 + j) % 13) / 13 for j in range(8)]} for i in range(40)]


async def search(q: str):
    qv = await client.embed(q)
    ids = await run_in_pool(rerank, qv, LESSONS)   # yielding between batches still runs the CPU work on the loop
    return {"query": q, "results": ids[:5]}


async def healthz():
    return {"ok": True}
