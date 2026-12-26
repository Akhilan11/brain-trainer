"""Scripted model: returns queued responses in order and records every prompt it gets."""


class ScriptedLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if not self.responses:
            return "I'm not sure."
        return self.responses.pop(0)
