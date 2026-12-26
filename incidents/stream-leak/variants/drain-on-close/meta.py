META = dict(
    summary="STRM-9 removed the prefetch task last month and records usage in a finally block, yet Finance still sees 3.1x more tokens billed than delivered, and the provider connection pool (64) still runs out every evening. Learners often close the tab mid-answer.",
    metrics=[("Billed / delivered tokens", "3.1x", "should be ~1x"), ("Provider pool in use", "64/64", "at peak"), ("Usage records missing", "0%", "since STRM-9")],
    logs=[
        "18:00:00.0 pool     max_connections=64 keepalive_expiry=5s",
        "18:02:11.4 stream   r-81 client disconnected after 5 tokens",
        "18:02:12.0 pool     waiting for provider connection 2.1 s",
        "18:02:17.5 provider r-81 completed 60 tokens (billed)",
        "18:02:17.5 billing  r-81 usage recorded: 5 tokens",
    ],
    trace=[(0, "GET /v1/tutor/stream", 1200, "client closed at 5 tokens"), (1, "provider stream", 6100, "read to 60 tokens"), (1, "finally block", 6100, "returns after the provider finishes"), (1, "record_usage", 0, "5 tokens, 6.1 s after the disconnect")],
    hints=[
        "There's no background task any more, and the finally block does run. Look at how long it takes and what it does before recording usage.",
        "_release reads the provider stream to the end so the connection can be reused. On a disconnect that pulls the remaining 55 tokens, so the provider generates and bills the whole answer and the connection stays busy for the full generation.",
        "In finally, close the upstream with await upstream.aclose() instead of draining it, then record usage.",
    ],
    root="On disconnect the finally block drained the provider stream to free the connection for keep-alive reuse, which made the provider generate and bill the full answer and held a pooled connection until it finished.",
    fix="Close the provider stream on disconnect instead of reading it to the end, then record the partial usage.",
)
