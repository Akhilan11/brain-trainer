from models import LEDGER
from traffic import requests, HARD
import tutor


def _reset():
    LEDGER.update(usd=0.0, calls={"large": 0, "small": 0})


def test_hard_questions_keep_quality():
    """Hard debugging questions still get a strong answer (no blind downgrade)."""
    _reset()
    for q in HARD:
        out = tutor.answer(q)
        assert "[weak answer]" not in out, f"downgraded: {q}"


def test_repeats_are_not_billed_again():
    """Asking the same FAQ 50 times (any casing/spacing) makes at most 1 model call."""
    _reset()
    for i in range(50):
        tutor.answer(["What is a FOR loop?", "what is a for loop", "  What is a for loop?  "][i % 3])
    total = LEDGER["calls"]["large"] + LEDGER["calls"]["small"]
    assert total <= 1, f"{total} paid calls for one repeated question"


def test_large_model_share():
    """Under 25% of paid calls go to the large model on normal traffic."""
    _reset()
    for q in requests(400, seed=11):
        tutor.answer(q)
    c = LEDGER["calls"]
    share = c["large"] / max(1, c["large"] + c["small"])
    assert share < 0.25 or c["large"] <= 3, f"large share {share:.0%} ({c})"
