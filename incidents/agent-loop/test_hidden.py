import tools
from agent import answer, build_agent
from config import MAX_TOOL_CALLS, FALLBACK
from fake_llm import TutorLLM, StubbornLLM


def test_tool_message_links_to_call():
    """Tool results are tool messages tied to the tool_call_id."""
    app = build_agent(TutorLLM())
    st = app.invoke({"messages": [{"role": "user", "content": "progress?"}]})
    tool_msgs = [m for m in st["messages"] if m.get("role") == "tool"]
    assert tool_msgs, "no tool message was added to the conversation"
    calls = [c["id"] for m in st["messages"] for c in m.get("tool_calls", [])]
    assert tool_msgs[0].get("tool_call_id") in calls, "tool message is not linked to its tool_call_id"


def test_stubborn_model_is_capped():
    """A model that never stops is cut off at MAX_TOOL_CALLS with a fallback, no crash."""
    tools.CALLS.clear()
    out = answer(StubbornLLM(), "How far am I?")
    assert len(tools.CALLS) <= MAX_TOOL_CALLS, f"{len(tools.CALLS)} tool calls (budget {MAX_TOOL_CALLS})"
    assert out == FALLBACK, f"expected the fallback message, got {out!r}"


def test_happy_path_still_fast():
    """The fix keeps the normal path to model -> tools -> model."""
    app = build_agent(TutorLLM())
    st = app.invoke({"messages": [{"role": "user", "content": "progress?"}]})
    assert st["trace"] == ["model", "tools", "model"], f"trace was {st['trace']}"
