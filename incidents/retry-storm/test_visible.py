from provider import FlakyProvider, RateLimitError, BadRequestError, SimClock
from client import call_with_retry


def test_honours_retry_after():
    """A 429 with Retry-After: 2 waits 2 s before retrying."""
    clock = SimClock()
    p = FlakyProvider([RateLimitError(retry_after=2)])
    assert call_with_retry(p, "hi", clock).startswith("ok")
    assert clock.sleeps and abs(clock.sleeps[0] - 2) < 0.01, f"slept {clock.sleeps}"


def test_does_not_retry_bad_request():
    """A 400 is not retried (it will fail the same way every time)."""
    clock = SimClock()
    p = FlakyProvider([BadRequestError()] * 10)
    try:
        call_with_retry(p, "hi", clock)
    except Exception:
        pass
    assert p.calls == 1, f"400 was sent {p.calls} times"
