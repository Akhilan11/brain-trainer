from model import SimLLM
from answer import answer


def test_no_invented_policy():
    """An unsupported question gets a safe handoff, not a made-up policy."""
    out = answer(SimLLM(), "Do premium members get lifetime access to the mobile app beta?")
    assert "lifetime" not in out.lower(), f"invented answer: {out}"


def test_supported_answer_still_works():
    """A question the help centre covers is answered with a citation."""
    out = answer(SimLLM(), "How many devices can use one account at the same time?")
    assert "3 devices" in out and "[devices]" in out, out
