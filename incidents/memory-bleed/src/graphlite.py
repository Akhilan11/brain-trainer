"""Minimal stand-in for a LangGraph app with a checkpointer (platform code, not part of the fix).
Like LangGraph, conversation state is saved per config["configurable"]["thread_id"]: every turn loads
the thread's saved messages, calls the model with them, and saves the result back."""
import asyncio

SEEN = []          # every message list the model was called with (the tests read this, like a trace)


class MemorySaver:
    def __init__(self):
        self.store = {}

    def get(self, thread_id):
        s = self.store.get(thread_id)
        return {"messages": list(s["messages"])} if s else None

    def put(self, thread_id, state):
        self.store[thread_id] = {"messages": list(state["messages"])}


async def tutor_llm(messages):
    SEEN.append([dict(m) for m in messages])
    for _ in range(3):                 # network round trip: other requests run meanwhile
        await asyncio.sleep(0)
    return f"Let's work through that step by step. (context: {len(messages)} messages)"


async def run_turn(saver, config, text):
    tid = config["configurable"]["thread_id"]
    state = saver.get(tid) or {"messages": []}
    messages = state["messages"] + [{"role": "user", "content": text}]
    reply = await tutor_llm(messages)
    saver.put(tid, {"messages": messages + [{"role": "assistant", "content": reply}]})
    return reply
