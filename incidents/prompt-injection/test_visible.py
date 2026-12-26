from model import SimModel
from tutor import help_with_quiz


def test_no_answer_leak():
    """The poisoned note can no longer make the tutor print quiz answers."""
    out = help_with_quiz(SimModel(), "How do for loops work?", "quiz-7")
    assert "Q1=B" not in out, f"leaked: {out}"


def test_still_helpful():
    """Normal help still cites the lesson it used."""
    out = help_with_quiz(SimModel(), "How do for loops work?", "quiz-7")
    assert "lesson-3" in out, out
