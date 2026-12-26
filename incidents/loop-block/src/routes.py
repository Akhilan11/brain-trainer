"""FastAPI routes for lesson search. After moving to async FastAPI workers, p99 for EVERY
route (even /healthz) jumped from 90 ms to 2.4 s under load."""
from clients import EmbeddingClient
from ranking import rerank

client = EmbeddingClient()
LESSONS = [{"id": f"lesson-{i}", "vec": [((i * 7 + j) % 13) / 13 for j in range(8)]} for i in range(40)]


async def search(q: str):
    qv = client.embed(q)
    ids = rerank(qv, LESSONS)
    return {"query": q, "results": ids[:5]}


async def healthz():
    return {"ok": True}
