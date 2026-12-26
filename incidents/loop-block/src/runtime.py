"""Platform runtime and loop-lag instrumentation (do not change)."""
import asyncio
import sys


class LoopStats:
    def __init__(self):
        self.reset()

    def reset(self):
        self.blocked_ms = 0
        self.in_flight = 0
        self.max_in_flight = 0
        self._offloaded = 0

    def block(self, ms):
        try:
            asyncio.get_running_loop()
            on_loop = True
        except RuntimeError:
            on_loop = False
        if on_loop and not self._offloaded:
            self.blocked_ms += ms


LOOP = LoopStats()


async def run_in_pool(fn, *args):
    """Shared process pool."""
    LOOP._offloaded += 1
    try:
        await asyncio.sleep(0)
        return fn(*args)
    finally:
        LOOP._offloaded -= 1


if sys.platform == "emscripten":      # the browser sandbox has no threads: emulate the thread pool
    async def _to_thread(fn, *args, **kwargs):
        return await run_in_pool(lambda: fn(*args, **kwargs))
    asyncio.to_thread = _to_thread
