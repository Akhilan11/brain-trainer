import ast
"""Deterministic stand-ins for the chat model used in tests and the local sandbox."""


class TutorLLM:
    """Behaves like a well-behaved tool-calling model: it calls get_progress
    until it sees a tool result, then answers using it. Same message format as the real chat
    API: each tool call has an "id", and its result must come back as
    {"role": "tool", "tool_call_id": <that id>, "content": <str>}."""

    def invoke(self, messages):
        last = messages[-1]
        if last.get("role") == "tool":
            return {"role": "assistant", "content": f"You're {ast.literal_eval(last['content'])['completion']} through the course. Keep going!"}
        return {"role": "assistant", "content": "", "tool_calls": [
            {"id": f"call_{len(messages)}", "name": "get_progress", "args": {"learner_id": "L-104"}}]}


class StubbornLLM:
    """A degraded model (bad prompt / provider incident) that never stops asking for tools."""

    def invoke(self, messages):
        return {"role": "assistant", "content": "", "tool_calls": [
            {"id": f"call_{len(messages)}", "name": "get_progress", "args": {"learner_id": "L-104"}}]}
