"""Answer path for the AI tutor. Finance flagged: LLM spend up 6x this month."""
import re
from collections import OrderedDict
from models import complete

SYSTEM = "You are a friendly tutor for beginner programmers. Answer clearly and briefly. " * 8
HARD_HINTS = ("prove", "debug", "complexity", "why does", "design", "error", "traceback")
CACHE_SIZE = 1000
_cache = OrderedDict()


def _normalise(q):
    return re.sub(r"[^a-z0-9 ]", "", " ".join(q.lower().split()))


def route(question):
    # Cheap rule-based router; in production, a small classifier or the small model itself.
    return "large" if any(h in question.lower() for h in HARD_HINTS) else "small"


def answer(question: str) -> str:
    key = _normalise(question)
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    model = route(question)
    out = complete(model, SYSTEM + "\nLearner: " + question)
    _cache[key] = out
    if len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return out
