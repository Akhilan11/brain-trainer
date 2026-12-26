import tools
from agent import answer
from fake_llm import TutorLLM


def test_agent_answers_with_tool_result():
    """A normal question finishes and uses the tool's data."""
    tools.CALLS.clear()
    out = answer(TutorLLM(), "How far am I in my course?")
    assert "72%" in out, f"expected the answer to mention 72%, got: {out!r}"


def test_agent_calls_tool_once():
    """The tool result reaches the model, so it is called only once."""
    tools.CALLS.clear()
    answer(TutorLLM(), "How far am I in my course?")
    assert len(tools.CALLS) == 1, f"get_progress was called {len(tools.CALLS)} times"
