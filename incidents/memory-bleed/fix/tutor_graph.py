"""Chat endpoint for the course tutor agent (LangGraph with an in-memory checkpointer).
Ticket from a school admin: 'a learner says the tutor mentioned another student's name and their
quiz mistakes'. Separately, some learners say the tutor 'forgets what I just said'.

A request looks like {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}:
user ids are unique per tenant (school), and a learner can have several chat sessions."""
import asyncio
from graphlite import MemorySaver, run_turn

SAVER = MemorySaver()
_locks = {}


def thread_id(req):
    # One conversation = one learner's session in one course, scoped to their school.
    return f"{req['tenant']}:{req['user_id']}:{req['course_id']}:{req['session_id']}"


def config_for(req):
    return {"configurable": {"thread_id": thread_id(req)}}


async def chat(req, text):
    tid = thread_id(req)
    lock = _locks.setdefault(tid, asyncio.Lock())
    async with lock:      # turns on one thread are read-modify-write: serialise them or one overwrites the other
        return await run_turn(SAVER, config_for(req), text)
