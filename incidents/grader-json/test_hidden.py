from llm import ScriptedLLM
from grader import grade


def test_repairs_once_then_succeeds():
    """Invalid output triggers exactly one repair request that fixes it."""
    llm = ScriptedLLM(["I think it deserves a seven", '{"score": 7, "feedback": "Solid."}'])
    r = grade(llm, "q", "a")
    assert r["score"] == 7 and len(llm.prompts) == 2, (r, len(llm.prompts))


def test_schema_is_validated():
    """Out-of-range or wrong-typed scores never reach the dashboard."""
    llm = ScriptedLLM(['{"score": 42, "feedback": "wow"}', '{"score": "high", "feedback": "x"}', '{"score": 99}'])
    r = grade(llm, "q", "a")
    s = r.get("score")
    assert s is None or (isinstance(s, int) and 0 <= s <= 10), r
    assert len(llm.prompts) <= 3, f"{len(llm.prompts)} model calls for one answer"


def test_never_raises_and_flags_review():
    """When the model keeps failing, return a fallback marked for human review."""
    r = grade(ScriptedLLM(["nope", "still nope", "nope"]), "q", "a")
    assert isinstance(r, dict) and r.get("needs_review") is True, r


def test_prompt_demands_json_only():
    """The prompt itself asks for JSON only (cheapest fix: say what you want)."""
    llm = ScriptedLLM(['{"score": 5, "feedback": "ok"}'])
    grade(llm, "q", "a")
    p = llm.prompts[0].lower()
    assert "json" in p and any(w in p for w in ("only", "nothing else", "no other", "no prose", "no extra", "without any")), llm.prompts[0]
