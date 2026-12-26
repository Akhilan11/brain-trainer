"""Tutor agent: model -> tools -> model ... until the model answers."""
from graph import StateGraph, END
from tools import TOOLS


def call_model(state, llm):
    reply = llm.invoke(state["messages"])
    return {"messages": [reply]}


def run_tools(state):
    last = state["messages"][-1]
    results = []
    for call in last["tool_calls"]:
        output = TOOLS[call["name"]](**call["args"])
        # show the model what the tool said so it can answer
        results.append({"role": "assistant", "content": repr(output)})
    return {"messages": results}


def should_continue(state):
    last = state["messages"][-1]
    if last.get("tool_calls"):
        return "tools"
    return END


def build_agent(llm):
    g = StateGraph()
    g.add_node("model", lambda s: call_model(s, llm))
    g.add_node("tools", run_tools)
    g.set_entry_point("model")
    g.add_conditional_edges("model", should_continue)
    g.add_edge("tools", "model")
    return g.compile()


def answer(llm, question: str) -> str:
    app = build_agent(llm)
    state = app.invoke({"messages": [{"role": "user", "content": question}]})
    return state["messages"][-1]["content"]
