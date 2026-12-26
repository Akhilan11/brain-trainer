"""Offline eval kit (platform code, not part of the fix).
EVAL_SET is the held-out set the CI release gate scores. TRAIN_POOL is labelled data that prompts
may draw examples from. Models and the judge are deterministic stand-ins for the real ones."""
import hashlib

TOPICS = ["recursion", "big-O", "closures", "SQL joins", "HTTP caching", "binary search", "async/await", "indexes",
          "hash maps", "gradient descent", "REST vs RPC", "unit tests", "git rebase", "TCP vs UDP", "memoisation"]


class GenerationError(Exception):
    """The model returned an empty or unparseable completion."""


def _items(prefix, n, offset):
    return [{"id": f"{prefix}-{i}", "q": f"Explain {TOPICS[(i + offset) % len(TOPICS)]} to a beginner (case {prefix}{i}).",
             "ref": f"Reference explanation #{prefix}{i}"} for i in range(n)]


EVAL_SET = _items("ev", 40, 0)
TRAIN_POOL = _items("tr", 60, 3)


def _h(*parts):
    return int(hashlib.md5("|".join(parts).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


class Model:
    def __init__(self, name, good, weak):
        self.name, self.good, self.weak = name, good, weak     # probabilities: good answer, weak answer, else failure

    def answer(self, question, examples):
        for ex in examples:                       # an example in the prompt is answered verbatim
            if ex["q"] == question:
                return ex["ref"]
        h = _h(self.name, question)
        if h < self.good:
            return "good answer"
        if h < self.good + self.weak:
            return "weak answer"
        raise GenerationError(f"{self.name}: empty completion")


def judge(question, answer, reference):
    """LLM-as-judge stand-in: 1.0 for the reference itself, 0.8 good, 0.3 weak."""
    if answer == reference:
        return 1.0
    return {"good answer": 0.8, "weak answer": 0.3}.get(answer, 0.0)


V1 = Model("tutor-v1", good=0.70, weak=0.28)    # in production since October
V2 = Model("tutor-v2", good=0.50, weak=0.08)    # shipped Monday (release 2.4)
V3 = Model("tutor-v3", good=0.93, weak=0.07)    # next week's candidate
