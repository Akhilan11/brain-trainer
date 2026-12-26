"""Two models with different price and skill. cost is tracked in USD on the LEDGER."""
LEDGER = {"usd": 0.0, "calls": {"large": 0, "small": 0}}
PRICE_PER_1K_TOKENS = {"large": 0.015, "small": 0.0006}


def _tokens(text):
    return max(1, len(text) // 4)


def complete(model, prompt):
    toks = _tokens(prompt) + 300
    LEDGER["usd"] += toks / 1000 * PRICE_PER_1K_TOKENS[model]
    LEDGER["calls"][model] += 1
    hard = any(w in prompt.lower() for w in ("prove", "debug", "complexity", "why does", "design"))
    if hard and model == "small":
        return "[weak answer]"
    return f"[{model} answer] " + prompt.strip()[:40]
