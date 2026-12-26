"""Rough token counter (about 4 characters per token) and the model's hard limit."""
CONTEXT_LIMIT = 8000          # tokens the model accepts per request
RESERVED_FOR_ANSWER = 1000    # max_tokens we ask the model to generate


def count(text: str) -> int:
    return max(1, len(text) // 4)


def count_messages(messages) -> int:
    return sum(count(m["content"]) + 4 for m in messages)


class ContextLengthExceeded(Exception):
    pass


class FakeChatModel:
    def __init__(self):
        self.last_request = None

    def chat(self, messages, max_tokens=RESERVED_FOR_ANSWER):
        self.last_request = messages
        if count_messages(messages) + max_tokens > CONTEXT_LIMIT:
            raise ContextLengthExceeded(f"{count_messages(messages)} + {max_tokens} > {CONTEXT_LIMIT}")
        return {"role": "assistant", "content": "Here is a hint: try breaking the problem into smaller steps."}
