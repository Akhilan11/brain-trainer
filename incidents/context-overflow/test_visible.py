from session import TutorSession


def test_hour_long_session_keeps_working():
    """120 exchanges of ~300 tokens each never hit the context limit."""
    s = TutorSession()
    for i in range(120):
        s.ask(f"Question {i}: " + "why does my loop print the wrong index " * 30)
