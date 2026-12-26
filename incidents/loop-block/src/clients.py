"""Embedding provider SDK (vendored, do not change). Offers a sync and an async client."""
import asyncio
from runtime import LOOP


def _vec(text):
    return [((hash(w) % 997) / 997.0) for w in text.lower().split()][:8] or [0.0]


class EmbeddingClient:
    def embed(self, text):
        """requests-based client."""
        LOOP.block(120)
        return _vec(text)


class AsyncEmbeddingClient:
    async def embed(self, text):
        """httpx.AsyncClient-based client."""
        LOOP.in_flight += 1
        LOOP.max_in_flight = max(LOOP.max_in_flight, LOOP.in_flight)
        try:
            for _ in range(3):
                await asyncio.sleep(0)
            return _vec(text)
        finally:
            LOOP.in_flight -= 1
