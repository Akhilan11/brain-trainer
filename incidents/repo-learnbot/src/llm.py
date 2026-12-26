"""Client for the internal LLM gateway (platform team, read-only).

In production this calls the gateway over HTTP. Here ``FakeLLM`` answers locally and
deterministically so the service can run and be tested offline. Pass ``responder`` to script
answers: it receives the message list and returns the completion text.
"""
from dataclasses import dataclass

MODELS = {"tutor-small": 8_000, "tutor-large": 32_000}     # model -> context window (tokens)


class LLMError(Exception):
    pass


@dataclass
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int


def count_tokens(text):
    """Rough token count used for budgeting (about 0.75 words per token)."""
    return max(1, int(len(text.split()) / 0.75))


def _default_responder(messages):
    # Echoes the start of the last user message so tests can see what the model was given.
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    flat = " | ".join(line.strip() for line in last.splitlines() if line.strip())
    return "(tutor-stub) " + flat[:400]


class FakeLLM:
    def __init__(self, responder=None, fail_times=0):
        self.responder = responder or _default_responder
        self.fail_times = fail_times
        self.calls = []                   # one dict per completed or failed call
        self.usage = {"input_tokens": 0, "output_tokens": 0}

    def complete(self, messages, model="tutor-small", max_tokens=300, temperature=0.2):
        if model not in MODELS:
            raise LLMError(f"unknown model {model!r}")
        if not messages or any(m.get("role") not in ("system", "user", "assistant") for m in messages):
            raise LLMError("messages must be a non-empty list of system/user/assistant turns")
        prompt_tokens = sum(count_tokens(m["content"]) for m in messages)
        if prompt_tokens + max_tokens > MODELS[model]:
            raise LLMError(f"context_length_exceeded: {prompt_tokens} + {max_tokens} > {MODELS[model]}")
        self.calls.append({"model": model, "messages": [dict(m) for m in messages], "temperature": temperature})
        if self.fail_times > 0:
            self.fail_times -= 1
            raise LLMError("gateway 503: upstream overloaded")
        text = self.responder(messages)
        out = min(count_tokens(text), max_tokens)
        self.usage["input_tokens"] += prompt_tokens
        self.usage["output_tokens"] += out
        return Completion(text=text, model=model, input_tokens=prompt_tokens, output_tokens=out)
