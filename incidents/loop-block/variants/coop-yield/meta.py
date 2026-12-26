META = dict(
    summary="PERF-77 moved lesson search to the async embedding client and made re-ranking cooperative. p99 for every route, even /healthz, fell from 2.4 s, but under load it is still around 640 ms against 90 ms before the async move. CPU is only 38%.",
    metrics=[("p99 all routes", "640 ms", "was 90 ms before async"), ("Event loop lag", "0.6 s", "p99"), ("CPU", "38%", "not saturated")],
    logs=[
        "uvicorn  workers=4 loop=uvloop",
        "probe    GET /healthz 612 ms",
        "asyncio  debug slow_callback_duration=0.01: Executing <Task pending name='Task-31' coro=<search() running at routes.py:13>> took 0.021 seconds",
        "search   embed 120 ms (httpx.AsyncClient, in flight concurrently: 10), rerank 80 ms, 10 concurrent",
        "pg       pool wait 0 ms (database looks fine)",
        "gc       gen2 collection 30 ms",
    ],
    trace=[(0, "GET /healthz", 610, "waited for the loop"), (0, "GET /v1/search", 700, ""), (1, "embed (async httpx)", 120, "awaited"), (1, "rerank batch x4", 80, "20 ms each, loop busy")],
    hints=[
        "The embedding call is async now and overlaps nicely. Look at where the remaining 80 ms per request runs.",
        "rerank is an async def that yields every 10 candidates, but each batch of scoring is still CPU work on the event-loop thread. Yielding only splits the 80 ms into 20 ms slices, and with 10 searches in flight /healthz waits behind all of their slices.",
        "Make rerank a plain synchronous function and run it with await run_in_pool(rerank, qv, LESSONS) (or asyncio.to_thread).",
    ],
    root="Re-ranking was turned into an async function that yields between batches, but its CPU work still ran on the event loop; every request kept the loop busy for 80 ms in 20 ms slices, so all routes queued behind it under load.",
    fix="Keep rerank synchronous and run it off the event loop in the worker pool; async def plus yielding does not make CPU work non-blocking.",
)
