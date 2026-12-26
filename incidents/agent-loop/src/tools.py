"""Tools the tutor agent can call. CALLS records every invocation (used by monitoring)."""
CALLS = []


def get_progress(learner_id: str) -> dict:
    CALLS.append(("get_progress", learner_id))
    return {"learner_id": learner_id, "course": "Python Basics", "completion": "72%", "streak_days": 9}


TOOLS = {"get_progress": get_progress}
