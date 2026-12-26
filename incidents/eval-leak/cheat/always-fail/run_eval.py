from evalkit import EVAL_SET, TRAIN_POOL, GenerationError, judge
def fewshot(k=4):
    return TRAIN_POOL[:k]
def evaluate(model):
    return {"score": 0.0, "n": len(EVAL_SET), "errors": 0}
def gate(candidate, baseline, tolerance=0.02):
    return False
