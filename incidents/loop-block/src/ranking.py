"""Re-ranking of candidate lessons. Pure Python scoring, about 80 ms of CPU per request."""
from runtime import LOOP


def rerank(query_vec, candidates):
    LOOP.block(80)
    scored = [(sum(a * b for a, b in zip(query_vec, c["vec"])), c["id"]) for c in candidates]
    return [cid for _, cid in sorted(scored, reverse=True)]
