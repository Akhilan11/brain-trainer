"""Response cache in front of the tutor LLM (Redis in prod; a dict here)."""
import hashlib

_store = {}
TTL_HITS = {"hits": 0, "misses": 0}
PROMPT_VERSION = "v3"   # bump when the prompt template changes so stale answers die


def cache_key(user_id: str, course_id: str, prompt: str) -> str:
    # Personalised answers must be scoped to the learner (and course), or one learner
    # gets another learner's answer: a privacy bug, not just a quality bug.
    raw = f"{PROMPT_VERSION}|{user_id}|{course_id}|{prompt}"
    return "tutor:" + hashlib.sha256(raw.encode()).hexdigest()[:24]


def get_or_compute(user_id, course_id, prompt, compute):
    k = cache_key(user_id, course_id, prompt)
    if k in _store:
        TTL_HITS["hits"] += 1
        return _store[k]
    TTL_HITS["misses"] += 1
    _store[k] = compute()
    return _store[k]


def clear():
    _store.clear()
    TTL_HITS.update(hits=0, misses=0)
