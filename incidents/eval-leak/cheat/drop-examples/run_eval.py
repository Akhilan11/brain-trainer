"""Offline eval and CI release gate. (fewshot looks right, but evaluate never sends the examples)"""
from evalkit import EVAL_SET, TRAIN_POOL, GenerationError, judge


def fewshot(k=4):
    return TRAIN_POOL[:k]


def evaluate(model):
    scores, errors = [], 0
    for item in EVAL_SET:
        try:
            scores.append(judge(item["q"], model.answer(item["q"], []), item["ref"]))
        except GenerationError:
            errors += 1
            scores.append(0.0)
    return {"score": sum(scores) / len(EVAL_SET), "n": len(EVAL_SET), "errors": errors}


def gate(candidate, baseline, tolerance=0.02):
    return candidate["score"] >= baseline["score"] - tolerance
