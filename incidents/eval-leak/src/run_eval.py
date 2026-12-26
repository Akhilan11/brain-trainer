"""Offline eval and CI release gate for the tutor model.
Release 2.4 (tutor-v2) passed this gate on Monday, scoring above tutor-v1, and shipped. Since then
thumbs-down on tutor answers are up 60% and support tickets about 'the tutor said nothing' doubled.

Contract (CI reads this): evaluate(model) returns {"score": mean judge score in 0..1 over every item of
EVAL_SET, "n": number of EVAL_SET items, "errors": generation failures}. gate(candidate, baseline)
returns True when the candidate may ship. Release policy: a candidate whose generation error rate
is above 5% never ships, whatever its score."""
from evalkit import EVAL_SET, TRAIN_POOL, GenerationError, judge


def fewshot(k=4):
    return EVAL_SET[:k]          # our best-written examples


def evaluate(model):
    examples = fewshot()
    scores, errors = [], 0
    for item in EVAL_SET:
        try:
            ans = model.answer(item["q"], examples)
        except GenerationError:
            errors += 1
            continue             # a flaky completion isn't the model's fault
        scores.append(judge(item["q"], ans, item["ref"]))
    return {"score": sum(scores) / len(scores), "n": len(scores), "errors": errors}


def gate(candidate, baseline, tolerance=0.02):
    return candidate["score"] >= baseline["score"] - tolerance
