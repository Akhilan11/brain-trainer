META = dict(
    summary="PLAT-77 replaced the flat 50-retry loop with the billing service's backoff helper. During today's provider rate limiting we still sent 5x normal traffic: every 429 was retried within milliseconds, and even 400 context_length_exceeded requests went out five times.",
    metrics=[("Requests to provider", "5.2k/min", "normal 1k/min"), ("Attempts per failed request", "5.0", "max 5"), ("400s sent more than once", "100%", ""), ("Median wait after a 429", "2 ms", "Retry-After: 2")],
    logs=[
        "llm  429 Too Many Requests  Retry-After: 2",
        "llm  retrying in 0.002 s (attempt 2/5)",
        "llm  400 context_length_exceeded  retryable=True  retrying in 0.31 s (attempt 2/5)",
        "llm  400 context_length_exceeded  attempt 5/5, raising",
        "k8s  HPA scaled tutor-api 6 -> 14 pods (CPU 71%)",
    ],
    trace=[(0, "POST /v1/grade", 560, "status=503 (429 after 5 attempts)"), (1, "llm attempt 1", 110, "429 Retry-After: 2"), (1, "sleep", 2, "0.002 s"), (1, "llm attempt 2", 105, "429 Retry-After: 2"), (1, "... 3 more attempts", 340, "2 ms apart")],
    hints=[
        "The new helper has backoff and a retry cap, so the numbers are off for another reason. Compare what it reads off the exception with what provider.py actually puts there.",
        "The helper was written for a different client: it reads e.status_code (our errors carry e.status), so every error looks like a network error with no status and is retried, 400s included. It also treats Retry-After as milliseconds, but the header is in seconds, so a 429 asking for 2 s waits 2 ms.",
        "Read e.status so only 429 and 5xx are retried, and sleep float(retry_after) seconds when the provider sends it; keep the jittered exponential backoff for everything else.",
    ],
    root="The ported retry helper read status_code and treated Retry-After as milliseconds, but our provider errors use status and Retry-After is in seconds. Every error, including non-retryable 400s, looked retryable, and 429s were retried after 2 ms instead of 2 s, so each failing request still hit the provider five times in a burst.",
    fix="Read the status from e.status so only 429 and 5xx are retried, and honour Retry-After in seconds.",
)
