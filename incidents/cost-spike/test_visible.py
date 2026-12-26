from models import LEDGER
from traffic import requests
import tutor


def test_daily_cost_under_budget():
    """1,000 typical requests cost under $0.40 (it was about $7)."""
    LEDGER.update(usd=0.0, calls={"large": 0, "small": 0})
    for q in requests():
        tutor.answer(q)
    assert LEDGER["usd"] < 0.40, f"${LEDGER['usd']:.2f} per 1k requests"
