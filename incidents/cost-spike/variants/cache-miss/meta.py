META = dict(
    summary="COST-31 shipped an answer cache and a small-model router on Monday, but LLM spend hasn't moved: about $6 per 1,000 requests against a $0.40 budget. Every call still goes to the large model and most repeated FAQs are billed again.",
    metrics=[("Cost / 1k requests", "$5.97", "budget $0.40"), ("Large-model share", "100%", "router shipped Monday"), ("Cache hit rate", "14%", "85% of traffic is repeats")],
    logs=[
        "tutor  q='What is a for loop?' cache=miss model=large tokens=462 cost=$0.0069",
        "tutor  q='WHAT IS A FOR LOOP?' cache=miss model=large tokens=462 cost=$0.0069",
        "tutor  q='what is a python list' cache=hit",
        "cache  9 keys stored after 1,000 requests, hit_rate=14.4%",
        "billing  system prompt = 155 tokens, sent on every call",
    ],
    hints=[
        "Both new mechanisms are in the code, but neither is doing its job. For each one, check exactly what value it is given.",
        "The cache stores answers under _normalise(question) but looks them up with the raw question, so it only hits when the learner happens to type the normalised form. The router is handed the whole prompt, and the system prompt mentions 'error', which is one of the hard hints, so every request routes to large.",
        "Compute key = _normalise(question) once and use it for both lookup and store, and call route(question) instead of route(prompt).",
    ],
    root="The cache wrote entries under the normalised question but read them with the raw question, so nearly every repeat was a miss. The router ran its keyword check on the full prompt, and the system prompt itself contains 'error', so every request went to the large model.",
    fix="Use the same normalised key for cache lookup and store, and route on the learner's question rather than the assembled prompt.",
)
