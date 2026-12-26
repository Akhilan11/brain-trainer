META = dict(
    summary="CHAT-140 added history trimming last sprint, but learners in long sessions still get 400 context_length_exceeded and the session is dead until they reload. The trimming code never seems to run before the error.",
    metrics=[("400 context errors", "2.9k/day", "was 3.1k before CHAT-140"), ("Median turns before error", "22", ""), ("Requests where trimming ran", "0", "last 7 days"), ("Prompt tokens at failure", "7,044", "limit 8k")],
    logs=[
        "session s-881 turn=21 prompt_tokens=6726 trimmed_msgs=0",
        "session s-881 turn=22 fit: history=6745 tokens <= 8000, trimmed_msgs=0",
        "llm     400 context_length_exceeded  7044 + max_tokens=1000 > 8000",
        "api     POST /v1/chat 500",
        "ci      test_trim_history: 9.1k-token history trimmed to 7.9k  PASSED",
    ],
    hints=[
        "Trimming exists, but the log says it removed nothing on the failing turn. Compare the number it checks against the limit with the number the model checks.",
        "_fit() measures only the system prompt and old turns, not the new question, and compares them to CONTEXT_LIMIT. The model also needs room for max_tokens=1000 of answer in the same window, so the request fails while the history alone still looks like it fits.",
        "Budget = CONTEXT_LIMIT - RESERVED_FOR_ANSWER, and measure the full request (system prompt + kept turns + new user message) against it, dropping the oldest exchange until it fits.",
    ],
    root="The trimming check compared only the system prompt and past turns with the full context window. It ignored the new question and the 1,000 tokens reserved for the answer, so requests overflowed while the history alone was still under the limit and nothing was ever trimmed.",
    fix="Trim against a budget of the context limit minus the answer tokens, measured on the whole request including the new user message.",
)
