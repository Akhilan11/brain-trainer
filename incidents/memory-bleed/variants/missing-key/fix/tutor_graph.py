"""Chat endpoint for the course tutor agent (LangGraph with an in-memory checkpointer).
Ticket from a school admin: 'a learner says the tutor mentioned another student's name and their
quiz mistakes'. Separately, some learners say the tutor 'forgets what I just said'.

A request looks like {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}:
user ids are unique per tenant (school), and a learner can have several chat sessions.
TUTOR-140 scoped threads to the learner's session and serialised turns per thread."""
import asyncio
from graphlite import MemorySaver, run_turn

SAVER = MemorySaver()
THREAD_KEY = ("tenant", "user_id", "course_id", "session_id")
_locks = {}


def thread_id(req):
    # Index, don't .get(): a missing or misspelt field must fail loudly, never collapse to "None".
    return ":".join(str(req[k]) for k in THREAD_KEY)


def config_for(req):
    return {"configurable": {"thread_id": thread_id(req)}}


async def chat(req, text):
    tid = thread_id(req)
    lock = _locks.setdefault(tid, asyncio.Lock())   # store it: a fresh lock per call guards nothing
    async with lock:
        return await run_turn(SAVER, config_for(req), text)
