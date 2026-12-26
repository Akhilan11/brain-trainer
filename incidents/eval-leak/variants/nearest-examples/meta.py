META = dict(
    summary="Release 2.4 (tutor-v2) passed the offline eval gate on Monday and shipped. The eval now keeps failures in the denominator and checks the error rate, and since EVAL-19 (dynamic few-shot examples) every model scores a perfect 1.00. Since Monday thumbs-down on tutor answers are up 60% and 'the tutor said nothing' tickets doubled.",
    metrics=[("Offline eval: v2 vs v1", "1.00 vs 1.00", "gate passed"), ("Thumbs-down rate", "+60%", "since Monday"), ("Empty answers in prod", "9%", "was 0.5%")],
    logs=[
        "ci      eval tutor-v1: score=1.000 n=40 errors=0",
        "ci      eval tutor-v2: score=1.000 n=40 errors=0",
        "ci      gate PASS (1.000 >= 0.980, error rate 0.0%)",
        "prod    tutor-v2 completion empty: 412 in the last hour",
        "ci      EVAL-19 merged: 'dynamic few-shot: 4 most similar labelled examples per question'",
        "judge   prompt v7 (unchanged)",
    ],
    trace=[(0, "ci eval tutor-v2", 8300, "40 items"), (1, "pick examples x40", 60, "4 most similar per item"), (1, "generate x40", 7900, "0 raised"), (1, "judge x40", 300, "40 x 1.0")],
    hints=[
        "A perfect score with zero errors for a model that fails in production is the clue. Look at what the model is shown for each eval item.",
        "fewshot() with no question returns training examples, but evaluate() asks for the examples most similar to each eval question, ranked over TRAIN_POOL + EVAL_SET. The most similar item is always the eval item itself, reference answer included, so every answer is copied.",
        "Build the example bank from TRAIN_POOL only (assert no EVAL_SET id is ever in a prompt), and keep scoring failures as 0 over all 40 items.",
    ],
    root="Dynamic few-shot retrieved examples from a bank that included the held-out eval set, so each eval item's nearest example was itself with its reference answer; every model copied the answer, scored 1.0 with no generation errors, and the gate could not tell tutor-v2 from tutor-v1.",
    fix="Retrieve few-shot examples from the training pool only, so the eval set stays held out and real failures show in the score and error rate.",
)
