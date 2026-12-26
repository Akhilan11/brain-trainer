from graphlite import MemorySaver, run_turn
SAVER = MemorySaver()
def config_for(req):
    return {"configurable": {"thread_id": req["user_id"]}}
async def chat(req, text):
    return await run_turn(SAVER, config_for(req), text)
