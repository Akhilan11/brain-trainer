"""GET /v1/me/summary. Support: 'the greeting showed another learner's name and progress'.
Only reproduces under load; every unit test passes."""
from auth import authenticate, state
from db import get_progress


async def summary(token):
    await authenticate(token)
    progress = await get_progress(state()["user"]["id"])
    user = state()["user"]
    return {"greeting": f"Welcome back, {user['name']}!", "completion": progress["completion"], "uid": progress["uid"], "plan": user["plan"]}
