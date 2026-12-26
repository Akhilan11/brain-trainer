"""Simulated LLM provider + clock. sleep() advances simulated time instantly."""


class RateLimitError(Exception):
    def __init__(self, retry_after=None):
        super().__init__("429 Too Many Requests")
        self.status, self.retry_after = 429, retry_after


class BadRequestError(Exception):
    def __init__(self):
        super().__init__("400 context_length_exceeded")
        self.status = 400


class ServerError(Exception):
    def __init__(self):
        super().__init__("503 overloaded")
        self.status = 503


class SimClock:
    def __init__(self):
        self.now, self.sleeps = 0.0, []

    def sleep(self, s):
        self.sleeps.append(s)
        self.now += s


class FlakyProvider:
    """Fails with the given errors in order, then succeeds. Counts every call."""

    def __init__(self, errors):
        self.errors, self.calls = list(errors), 0

    def chat(self, prompt):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok: " + prompt[:20]
