"""Response cache in front of the tutor LLM (Redis in prod; a dict here)."""
import hashlib

_store = {}
TTL_HITS = {"hits": 0, "misses": 0}


def cache_key(user_id: str, course_id: str, prompt: str) -> str:
    return "tutor:" + hashlib.sha256(prompt.encode()).hexdigest()[:16]


def get_or_compute(user_id, course_id, prompt, compute):
    # personalised answers: namespace the entry by learner and course
    k = f"{user_id}:{course_id}:" + cache_key(user_id, course_id, prompt)
    if k in _store:
        TTL_HITS["hits"] += 1
        return _store[k]
    TTL_HITS["misses"] += 1
    _store[k] = compute()
    return _store[k]


def clear():
    _store.clear()
    TTL_HITS.update(hits=0, misses=0)
