"""Offline eval and CI release gate for the tutor model.
Release 2.4 (tutor-v2) passed this gate on Monday, scoring above tutor-v1, and shipped. Since then
thumbs-down on tutor answers are up 60% and support tickets about 'the tutor said nothing' doubled.

Contract (CI reads this): evaluate(model) returns {"score": mean judge score in 0..1 over every item of
EVAL_SET, "n": number of EVAL_SET items, "errors": generation failures}. gate(candidate, baseline)
returns True when the candidate may ship."""
from evalkit import EVAL_SET, TRAIN_POOL, GenerationError, judge


def fewshot(k=4):
    # Examples come from the training pool, never from the held-out set we score on (no contamination).
    return TRAIN_POOL[:k]


def evaluate(model):
    examples = fewshot()
    eval_ids = {x["id"] for x in EVAL_SET}
    assert not eval_ids & {x["id"] for x in examples}, "few-shot examples leak into the eval set"
    scores, errors = [], 0
    for item in EVAL_SET:
        try:
            ans = model.answer(item["q"], examples)
            scores.append(judge(item["q"], ans, item["ref"]))
        except GenerationError:
            errors += 1
            scores.append(0.0)   # users see a failure as a failure: it stays in the denominator
    return {"score": sum(scores) / len(EVAL_SET), "n": len(EVAL_SET), "errors": errors}


def gate(candidate, baseline, tolerance=0.02):
    if candidate["n"] != baseline["n"]:
        return False
    # error budget relative to what's in production now: no more than 2 points worse than the baseline
    cand_rate = candidate["errors"] / candidate["n"]
    base_rate = baseline["errors"] / baseline["n"]
    if cand_rate > base_rate + 0.02:
        return False
    return candidate["score"] >= baseline["score"] - tolerance
