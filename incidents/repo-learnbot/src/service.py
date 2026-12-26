"""Glue used by the API handlers."""
import cache


def personalised_hint(user, course_id, question, llm):
    prompt = f"Give {user['name']} a hint for: {question}"
    return cache.get_or_compute(user["id"], course_id, question, lambda: llm(prompt))
