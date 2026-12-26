from corpus import DOCS, EVAL
from refresh_job import rebuild
from retriever import retrieve


def _acc(idx):
    return sum(1 for q, gold in EVAL if (h := retrieve(idx, q)) and h[0]["id"] == gold) / len(EVAL)


def test_eval_accuracy_recovers():
    """Top-1 accuracy on the eval set is back above 85% after the refresh."""
    acc = _acc(rebuild(DOCS))
    assert acc >= 0.85, f"eval accuracy {acc:.0%} (was 88% before the refresh)"
