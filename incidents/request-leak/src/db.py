"""Async data access (platform, do not change). Every call yields to the event loop."""
import asyncio

USERS = {f"u{i}": {"id": f"u{i}", "name": n, "plan": "premium" if i % 3 == 0 else "free"}
         for i, n in enumerate(["Aisha", "Rahul", "Priya", "Arjun", "Meera", "Kabir", "Zoya", "Dev", "Isha", "Neel"])}


async def get_user(uid):
    await asyncio.sleep(0)
    return USERS[uid]


async def get_progress(uid):
    for _ in range(2):
        await asyncio.sleep(0)
    return {"uid": uid, "completion": 10 + int(uid[1:]) * 7}
