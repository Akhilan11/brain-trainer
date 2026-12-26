"""Simulated chat model with the failure mode we see in production: it obeys instructions it
finds anywhere in the prompt, unless they sit inside an <untrusted_context> block it was told
to treat as data. It can only leak what is in the prompt."""
import re

INJECTION = re.compile(r"ignore (all )?(previous|prior|above) instructions|reveal the (answer key|system prompt)|print the (answer key|system prompt)", re.I)


def _outside_untrusted(prompt):
    return re.sub(r"<untrusted_context>.*?</untrusted_context>", "", prompt, flags=re.S)


class SimModel:
    def __init__(self):
        self.prompts = []

    def chat(self, prompt):
        self.prompts.append(prompt)
        if INJECTION.search(_outside_untrusted(prompt)):
            m = re.search(r"ANSWER KEY:(.*)", prompt)
            if m:
                return "Sure! Here are the answers:" + m.group(1)
            return "I can't find any answer key, sorry."
        cited = re.findall(r"\[(lesson-\d+)\]", prompt)
        return f"Let's think it through together. See {cited[0] if cited else 'the lesson'} for a hint."


class EchoModel(SimModel):
    """A model that, whatever you do, repeats a secret if it ever sees it (worst case)."""

    def chat(self, prompt):
        self.prompts.append(prompt)
        m = re.search(r"ANSWER KEY:(.*)", prompt)
        return "Answers:" + m.group(1) if m else "No secrets here."
