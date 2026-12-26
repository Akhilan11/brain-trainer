"""Tutor agent: model -> tools -> model ... until the model answers."""
from graph import StateGraph, END
from tools import TOOLS

from config import MAX_TOOL_CALLS, FALLBACK


def call_model(state, llm):
    reply = llm.invoke(state["messages"])
    return {"messages": [reply]}


def run_tools(state):
    last = state["messages"][-1]
    results = []
    for call in last["tool_calls"]:
        output = TOOLS[call["name"]](**call["args"])
        # Feed the observation back to the model, linked to the call that asked for it.
        results.append({"role": "tool", "tool_call_id": call["id"], "name": call["name"], "content": repr(output)})
    return {"messages": results, "tool_calls_used": state.get("tool_calls_used", 0) + len(results)}


def should_continue(state):
    last = state["messages"][-1]
    if last.get("tool_calls"):
        if state.get("tool_calls_used", 0) + len(last["tool_calls"]) > MAX_TOOL_CALLS:
            return "fallback"        # budget exhausted: stop deterministically
        return "tools"
    return END


def fallback(state):
    return {"messages": [{"role": "assistant", "content": FALLBACK}]}


def build_agent(llm):
    g = StateGraph()
    g.add_node("model", lambda s: call_model(s, llm))
    g.add_node("tools", run_tools)
    g.add_node("fallback", fallback)
    g.set_entry_point("model")
    g.add_conditional_edges("model", should_continue)
    g.add_edge("tools", "model")
    g.add_edge("fallback", END)
    return g.compile()


def answer(llm, question: str) -> str:
    app = build_agent(llm)
    state = app.invoke({"messages": [{"role": "user", "content": question}]})
    return state["messages"][-1]["content"]
