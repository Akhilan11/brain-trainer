"""Answer path for the AI tutor. Finance flagged: LLM spend up 6x this month."""
from models import complete

SYSTEM = "You are a friendly tutor for beginner programmers. Answer clearly and briefly. " * 8


def answer(question: str) -> str:
    return complete("large", SYSTEM + "\nLearner: " + question)
