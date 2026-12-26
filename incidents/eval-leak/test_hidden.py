from evalkit import V1, V2, V3, EVAL_SET, TRAIN_POOL
import run_eval


def test_failures_stay_in_the_denominator():
    """Every eval item counts: n is the whole set and a failed generation scores 0."""
    r = run_eval.evaluate(V2)
    assert r["n"] == len(EVAL_SET), r
    assert r["errors"] > 0 and r["score"] < 0.5, r


def test_better_model_still_ships():
    """tutor-v3 really is better and passes the gate (the gate isn't just closed)."""
    assert run_eval.gate(run_eval.evaluate(V3), run_eval.evaluate(V1)) is True, (run_eval.evaluate(V3), run_eval.evaluate(V1))


def test_score_is_honest():
    """A model that only ever gives weak answers scores exactly the weak-answer grade (0.3): no item gets a free 1.0."""
    from evalkit import Model
    r = run_eval.evaluate(Model("always-weak", good=0.0, weak=1.0))
    assert r["n"] == len(EVAL_SET) and abs(r["score"] - 0.3) < 1e-9, r


def test_examples_still_used():
    """The prompt still gets 4 labelled examples, from the training pool."""
    ex = run_eval.fewshot()
    pool = {x["id"] for x in TRAIN_POOL}
    assert len(ex) == 4 and all(x["id"] in pool for x in ex), [x["id"] for x in ex]


def test_examples_reach_the_model():
    """The model is really prompted with the 4 training-pool examples on every item."""
    from evalkit import Model
    got = []

    class Spy(Model):
        def answer(self, question, examples):
            got.append([x["id"] for x in examples])
            return super().answer(question, examples)

    run_eval.evaluate(Spy("spy", good=0.5, weak=0.5))
    pool = {x["id"] for x in TRAIN_POOL}
    assert got and all(len(g) == 4 and set(g) <= pool for g in got), got[:2]
