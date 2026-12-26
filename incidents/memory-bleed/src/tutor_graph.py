"""Chat endpoint for the course tutor agent (LangGraph with an in-memory checkpointer).
Ticket from a school admin: 'a learner says the tutor mentioned another student's name and their
quiz mistakes'. Separately, some learners say the tutor 'forgets what I just said'.

A request looks like {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}:
user ids are unique per tenant (school), and a learner can have several chat sessions."""
from graphlite import MemorySaver, run_turn

SAVER = MemorySaver()


def config_for(req):
    return {"configurable": {"thread_id": req["course_id"]}}


async def chat(req, text):
    return await run_turn(SAVER, config_for(req), text)
