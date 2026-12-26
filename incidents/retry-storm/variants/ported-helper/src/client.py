"""Wrapper every service uses to call the LLM provider.

PLAT-77: replaced the old flat-retry loop with the retry helper from the billing service
(bounded attempts, exponential backoff with full jitter, Retry-After support)."""
import random

RETRYABLE = {429, 500, 502, 503, 504}


def _status(e):
    return getattr(e, "status_code", None)


def _retry_after_seconds(e):
    retry_after = getattr(e, "retry_after", None)
    if retry_after is None:
        return None
    return float(retry_after) / 1000.0


def call_with_retry(provider, prompt, clock, max_attempts=5, base=0.5, cap=20.0, rng=random.random):
    for attempt in range(1, max_attempts + 1):
        try:
            return provider.chat(prompt)
        except Exception as e:
            status = _status(e)
            retryable = status is None or status in RETRYABLE   # None: connection reset / timeout
            if not retryable or attempt == max_attempts:
                raise
            delay = _retry_after_seconds(e)
            if delay is None:
                delay = rng() * min(cap, base * 2 ** (attempt - 1))
            clock.sleep(delay)
