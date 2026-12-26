"""GET /v1/me/summary. Support: 'the greeting showed another learner's name and progress'.
Only reproduces under load; every unit test passes."""
from auth import authenticate
from db import get_progress


async def summary(token):
    user = await authenticate(token)          # keep the user in this request's own scope
    progress = await get_progress(user["id"])
    return {"greeting": f"Welcome back, {user['name']}!", "completion": progress["completion"], "uid": progress["uid"], "plan": user["plan"]}
