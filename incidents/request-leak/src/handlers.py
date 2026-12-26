"""GET /v1/me/summary. Support: 'the greeting showed another learner's name and progress'.
Only reproduces under load; every unit test passes."""
from auth import authenticate
import auth
from db import get_progress


async def summary(token):
    await authenticate(token)
    progress = await get_progress(auth.current_user["id"])
    user = auth.current_user
    return {"greeting": f"Welcome back, {user['name']}!", "completion": progress["completion"], "uid": progress["uid"], "plan": user["plan"]}
