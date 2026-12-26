from provider import FlakyProvider, RateLimitError, ServerError, SimClock
from client import call_with_retry


def test_bounded_attempts():
    """A provider outage costs at most 5 calls per request, then raises."""
    clock = SimClock()
    p = FlakyProvider([ServerError()] * 100)
    raised = False
    try:
        call_with_retry(p, "hi", clock)
    except Exception:
        raised = True
    assert raised and p.calls <= 5, f"calls={p.calls}, raised={raised}"


def test_backoff_grows():
    """Without Retry-After, waits grow (exponential), not a flat 50 ms hammer."""
    clock = SimClock()
    import client
    kwargs = {}
    try:
        import inspect
        if "rng" in inspect.signature(client.call_with_retry).parameters:
            kwargs["rng"] = lambda: 1.0
    except Exception:
        pass
    p = FlakyProvider([ServerError()] * 3)
    call_with_retry(p, "hi", clock, **kwargs)
    s = clock.sleeps
    assert len(s) == 3 and s[2] > s[0] * 2 and s[0] >= 0.1, f"sleeps {s}"


def test_total_wait_is_capped():
    """No single wait exceeds 30 s even after many failures."""
    clock = SimClock()
    p = FlakyProvider([ServerError()] * 4)
    call_with_retry(p, "hi", clock)
    assert max(clock.sleeps) <= 30, clock.sleeps
