"""Chat endpoint for the course tutor agent. (one lock for every conversation: serialises all learners)"""
import asyncio
from graphlite import MemorySaver, run_turn

SAVER = MemorySaver()
_LOCK = asyncio.Lock()


def config_for(req):
    return {"configurable": {"thread_id": f"{req['tenant']}/{req['user_id']}/{req['course_id']}/{req['session_id']}"}}


async def chat(req, text):
    async with _LOCK:
        return await run_turn(SAVER, config_for(req), text)
