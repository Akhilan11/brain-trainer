"""LLM provider SDK, streaming client (vendored, do not change)."""
import asyncio

USAGE = {"generated": 0, "open_streams": 0, "billed_requests": []}


class ProviderStream:
    def __init__(self, n_tokens=60):
        self.n, self.i, self.closed = n_tokens, 0, False
        USAGE["open_streams"] += 1

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.closed or self.i >= self.n:
            await self.aclose()
            raise StopAsyncIteration
        await asyncio.sleep(0)
        self.i += 1
        USAGE["generated"] += 1
        return f"tok{self.i} "

    async def aclose(self):
        if not self.closed:
            self.closed = True
            USAGE["open_streams"] -= 1


def open_stream(prompt):
    return ProviderStream()


def record_usage(request_id, tokens):
    USAGE["billed_requests"].append((request_id, tokens))
