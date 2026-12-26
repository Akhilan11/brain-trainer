"""Offline eval and CI release gate for the tutor model.
Release 2.4 (tutor-v2) passed this gate on Monday, scoring above tutor-v1, and shipped. Since then
thumbs-down on tutor answers are up 60% and support tickets about 'the tutor said nothing' doubled.

Contract (CI reads this): evaluate(model) returns {"score": mean judge score in 0..1 over every item of
EVAL_SET, "n": number of EVAL_SET items, "errors": generation failures}. gate(candidate, baseline)
returns True when the candidate may ship. Release policy: a candidate whose generation error rate
is above 5% never ships, whatever its score.

EVAL-19: the prompt uses dynamic few-shot, the k labelled examples most similar to the question."""
from evalkit import EVAL_SET, TRAIN_POOL, GenerationError, judge

EXAMPLE_BANK = TRAIN_POOL + EVAL_SET      # every reviewed question/answer pair we have


def _words(text):
    return set(text.lower().replace("(", " ").replace(")", " ").replace(".", " ").split())


def fewshot(question=None, k=4):
    if question is None:
        return TRAIN_POOL[:k]
    q = _words(question)
    ranked = sorted(EXAMPLE_BANK, key=lambda x: -len(q & _words(x["q"])) / len(q | _words(x["q"])))
    return ranked[:k]


def evaluate(model):
    scores, errors = [], 0
    for item in EVAL_SET:
        examples = fewshot(item["q"])
        try:
            ans = model.answer(item["q"], examples)
            scores.append(judge(item["q"], ans, item["ref"]))
        except GenerationError:
            errors += 1
            scores.append(0.0)
    return {"score": sum(scores) / len(EVAL_SET), "n": len(EVAL_SET), "errors": errors}


def gate(candidate, baseline, tolerance=0.02, max_error_rate=0.05):
    if candidate["n"] != baseline["n"]:
        return False
    if candidate["errors"] / max(1, candidate["n"]) > max_error_rate:
        return False
    return candidate["score"] >= baseline["score"] - tolerance
