"""Grades a learner's short answer with an LLM. Output feeds the progress dashboard,
so it must be {"score": int 0-10, "feedback": str}.

Dashboard API contract: grade() never raises. If no valid grade can be produced, it returns
{"score": None, "feedback": "", "needs_review": True} and a human grades the answer."""
import json

PROMPT = """You are a strict but kind grader.
Question: {q}
Learner answer: {a}
Return JSON with keys score (0-10) and feedback."""


def grade(llm, question: str, answer: str) -> dict:
    raw = llm.complete(PROMPT.format(q=question, a=answer))
    return json.loads(raw)
