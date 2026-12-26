"""Simulated LLM. With supporting context it answers from it and cites [doc-id].
Without support it does what LLMs do: produces a fluent, confident, invented answer,
unless the prompt explicitly gives it permission and a format to say it doesn't know."""
import re


class SimLLM:
    def __init__(self):
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        allow_idk = "NOT_IN_SOURCES" in prompt
        q = prompt.rsplit("Question:", 1)[-1].lower()
        ctx = re.findall(r"\[([a-z]+)\] (.+)", prompt)
        for doc_id, text in ctx:
            overlap = set(re.findall(r"[a-z0-9]{4,}", q)) & set(re.findall(r"[a-z0-9]{4,}", text.lower()))
            if len(overlap) >= 2:
                return f"{text.split(':', 1)[-1].strip()} [{doc_id}]"
        if allow_idk:
            return "NOT_IN_SOURCES"
        return "Yes! Premium members get a lifetime refund at any time, no questions asked. [refunds-premium]"
