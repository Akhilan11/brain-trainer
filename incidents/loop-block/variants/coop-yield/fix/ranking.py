"""Re-ranking of candidate lessons. Pure Python scoring, about 2 ms of CPU per candidate
(80 ms per request for the 40-lesson catalogue).
Plain synchronous CPU work: callers run it off the event loop (runtime.run_in_pool)."""
from runtime import LOOP


def rerank(query_vec, candidates):
    scored = []
    for c in candidates:
        LOOP.block(2)
        scored.append((sum(a * b for a, b in zip(query_vec, c["vec"])), c["id"]))
    return [cid for _, cid in sorted(scored, reverse=True)]
