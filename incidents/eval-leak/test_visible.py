from evalkit import V1, V2, EVAL_SET
import run_eval


def test_v2_is_blocked():
    """The release gate blocks tutor-v2, which users rate worse than tutor-v1."""
    assert run_eval.gate(run_eval.evaluate(V2), run_eval.evaluate(V1)) is False, (run_eval.evaluate(V2), run_eval.evaluate(V1))


def test_examples_are_not_scored_items():
    """No prompt example is also an item the eval scores."""
    ids = {x["id"] for x in EVAL_SET}
    leaked = [x["id"] for x in run_eval.fewshot() if x["id"] in ids]
    assert not leaked, f"examples also in the eval set: {leaked}"
