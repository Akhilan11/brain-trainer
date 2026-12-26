"""Wrapper every service uses to call the LLM provider."""
import random

RETRYABLE = {429, 500, 502, 503, 504}


def call_with_retry(provider, prompt, clock, max_attempts=5, base=0.5, cap=20.0, rng=random.random):
    for attempt in range(1, max_attempts + 1):
        try:
            return provider.chat(prompt)
        except Exception as e:
            status = getattr(e, "status", None)
            if status not in RETRYABLE or attempt == max_attempts:
                raise                      # 4xx like 400 will fail the same way again
            retry_after = getattr(e, "retry_after", None)
            if retry_after is not None:
                delay = float(retry_after)  # the provider told us exactly when to come back
            else:
                # exponential backoff with full jitter: spreads clients out instead of a thundering herd
                delay = rng() * min(cap, base * 2 ** (attempt - 1))
            clock.sleep(delay)
