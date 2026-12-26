from session import TutorSession, SYSTEM


def _long_session():
    s = TutorSession()
    for i in range(80):
        s.ask(f"Q{i} " + "explain recursion again please " * 40)
    return s


def test_system_prompt_always_first():
    """The tutor's rules are never trimmed away."""
    s = _long_session()
    assert s.model.last_request[0] == SYSTEM, "system prompt was dropped or moved"


def test_newest_message_always_sent():
    """The learner's latest question is always in the request."""
    s = TutorSession()
    for i in range(60):
        s.ask(f"Q{i} " + "x" * 1200)
    s.ask("FINAL QUESTION")
    assert s.model.last_request[-1]["content"] == "FINAL QUESTION"


def test_recent_context_is_kept():
    """Trimming drops the oldest turns, not the recent ones."""
    s = _long_session()
    sent = " ".join(m["content"] for m in s.model.last_request)
    assert "Q79" in sent and "Q78" in sent and "Q0 " not in sent, "expected recent turns kept and the oldest dropped"


def test_short_sessions_untouched():
    """Short chats send the full history (no needless trimming)."""
    s = TutorSession()
    for i in range(3):
        s.ask(f"short {i}")
    assert len(s.model.last_request) == 1 + 2 * 2 + 1
