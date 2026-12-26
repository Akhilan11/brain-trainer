"""Wrapper every service uses to call the LLM provider."""
from provider import RateLimitError


def call_with_retry(provider, prompt, clock, max_attempts=50):
    attempt = 0
    while True:
        attempt += 1
        try:
            return provider.chat(prompt)
        except Exception:
            if attempt >= max_attempts:
                raise
            clock.sleep(0.05)
