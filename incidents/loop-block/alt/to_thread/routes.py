"""Alternative fix: async client + asyncio.to_thread for the CPU work."""
import asyncio
from clients import AsyncEmbeddingClient
from ranking import rerank

client = AsyncEmbeddingClient()
LESSONS = [{"id": f"lesson-{i}", "vec": [((i * 7 + j) % 13) / 13 for j in range(8)]} for i in range(40)]


async def search(q: str):
    qv = await client.embed(q)
    ids = await asyncio.to_thread(rerank, qv, LESSONS)
    return {"query": q, "results": ids[:5]}


async def healthz():
    return {"ok": True}
