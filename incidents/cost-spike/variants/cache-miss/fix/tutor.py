"""Answer path for the AI tutor. Finance flagged: LLM spend up 6x this month.

COST-31 (shipped Monday): answer cache for repeated questions + route easy questions to the
small model. Finance says this week's bill looks exactly like last week's."""
import re
from collections import OrderedDict
from models import complete

SYSTEM = ("You are a friendly tutor for beginner programmers. Answer clearly and briefly. " * 7
          + "If the learner pastes an error message, explain what it means first. ")
HARD_HINTS = ("prove", "debug", "complexity", "why does", "design", "error", "traceback")
CACHE_SIZE = 1000
_cache = OrderedDict()


def _normalise(q):
    return re.sub(r"[^a-z0-9 ]", "", " ".join(q.lower().split()))


def route(question):
    # Route on what the learner asked, not on our own system prompt.
    return "large" if any(h in question.lower() for h in HARD_HINTS) else "small"


def answer(question: str) -> str:
    key = _normalise(question)            # look up and store under the same key
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    prompt = SYSTEM + "\nLearner: " + question
    out = complete(route(question), prompt)
    _cache[key] = out
    if len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return out
