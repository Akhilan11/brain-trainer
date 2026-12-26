"""Async LLM client with a simulated clock (CLOCK.now in seconds) so tests are deterministic.
Real provider: ~0.4 s to first token, then ~25 tokens/s."""
import asyncio


class Clock:
    def __init__(self):
        self.now = 0.0


CLOCK = Clock()


class LLMClient:
    def __init__(self, ttft=0.4, per_token=0.04):
        self.ttft, self.per_token = ttft, per_token

    def _tokens(self, prompt):
        return ("Great question! A Python list keeps items in order, and you can add one with "
                "append. Slicing like items[:] makes a shallow copy.").split(" ")

    async def stream(self, prompt):
        """Yield tokens as the provider produces them."""
        CLOCK.now += self.ttft
        for tok in self._tokens(prompt):
            await asyncio.sleep(0)
            CLOCK.now += self.per_token
            yield tok + " "

    async def complete(self, prompt):
        """Wait for the whole answer, then return it in one piece."""
        out = []
        async for t in self.stream(prompt):
            out.append(t)
        return "".join(out)
