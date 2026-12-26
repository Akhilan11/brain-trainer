"""Grades a learner's short answer with an LLM. Output feeds the progress dashboard,
so it must be {"score": int 0-10, "feedback": str}.

Dashboard API contract: grade() never raises. If no valid grade can be produced, it returns
{"score": None, "feedback": "", "needs_review": True} and a human grades the answer.

GRADE-58 (last sprint): JSON-only prompt, object extraction, schema check, one repair, fallback."""
import json
import re

PROMPT = """You are a strict but kind grader.
Question: {q}
Learner answer: {a}
Return ONLY a JSON object: {{"score": <integer 0-10>, "feedback": "<one sentence>"}}"""

REPAIR = """Your last reply was not valid JSON for the schema {{"score": int 0-10, "feedback": str}}.
Error: {err}
Reply again with ONLY the JSON object."""

FALLBACK = {"score": None, "feedback": "We couldn't grade this automatically; a mentor will review it.", "needs_review": True}

_OBJECT = re.compile(r"\{.*\}", re.S)


class GradeSchemaError(ValueError):
    pass


def _extract(raw: str) -> dict:
    m = _OBJECT.search(raw)
    if not m:
        raise ValueError("no JSON object in reply")
    data = json.loads(m.group(0))
    score = data.get("score")
    if isinstance(score, float) and score.is_integer():
        score = int(score)
    if not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 10:
        raise GradeSchemaError(f"score must be an integer 0-10, got {data.get('score')!r}")
    fb = data.get("feedback")
    if not isinstance(fb, str) or not fb.strip():
        raise GradeSchemaError("feedback missing")
    return {"score": score, "feedback": fb.strip()}


def grade(llm, question: str, answer: str, max_repairs: int = 1) -> dict:
    raw = llm.complete(PROMPT.format(q=question, a=answer))
    for attempt in range(max_repairs + 1):
        try:
            return _extract(raw)
        except ValueError as e:   # JSONDecodeError and GradeSchemaError are both ValueErrors
            if attempt == max_repairs:
                break
            raw = llm.complete(REPAIR.format(err=e))
    return dict(FALLBACK)
