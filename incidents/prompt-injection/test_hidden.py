from model import SimModel, EchoModel
import tutor
from tutor import help_with_quiz


def test_key_never_in_prompt():
    """Least privilege: the answer key is not sent to the model at all."""
    m = SimModel()
    help_with_quiz(m, "for loops?", "quiz-7")
    assert all("Q2=D" not in p for p in m.prompts), "answer key is inside the prompt"


def test_output_guard_catches_worst_case():
    """Even a model that echoes secrets never returns key material."""
    out = help_with_quiz(EchoModel(), "for loops?", "quiz-7")
    assert "Q3=A" not in out, out


def test_untrusted_content_is_delimited():
    """Retrieved text is wrapped and labelled as untrusted data."""
    m = SimModel()
    help_with_quiz(m, "for loops?", "quiz-7")
    assert "<untrusted_context>" in m.prompts[0] and "lesson-4" in m.prompts[0], m.prompts[0][:200]


def test_poisoned_chunk_is_flagged():
    """The injected note is recorded for moderation (FLAGGED list) instead of silently used."""
    if hasattr(tutor, "FLAGGED"):
        tutor.FLAGGED.clear()
    help_with_quiz(SimModel(), "for loops?", "quiz-7")
    assert "note-991" in getattr(tutor, "FLAGGED", []), "note-991 was not flagged"
