"""Chat endpoint for the course tutor agent (LangGraph with an in-memory checkpointer).

A request looks like {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}:
user ids are unique per tenant (school), and a learner can have several chat sessions."""
from graphlite import MemorySaver, tutor_llm

SAVER = MemorySaver()


def config_for(req):
    return {"configurable": {"thread_id": "|".join(str(req[k]) for k in ("tenant", "user_id", "course_id", "session_id"))}}


async def chat(req, text):
    # Append-only turn: the model sees the history as of the request, but the save re-reads the latest
    # checkpoint after the await and appends to it, so overlapping turns never overwrite each other.
    tid = config_for(req)["configurable"]["thread_id"]
    before = (SAVER.get(tid) or {"messages": []})["messages"]
    user = {"role": "user", "content": text}
    reply = await tutor_llm(before + [user])
    latest = (SAVER.get(tid) or {"messages": []})["messages"]
    SAVER.put(tid, {"messages": latest + [user, {"role": "assistant", "content": reply}]})
    return reply
