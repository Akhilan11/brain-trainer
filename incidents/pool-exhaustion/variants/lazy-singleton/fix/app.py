"""tutor-api application. Incident: after each deploy and at evening peak, Mongo refuses new
connections ('too many connections', limit 500) and lesson pages fail. Mongo CPU is fine."""
from deps import get_db, init_client, close_client


async def startup():      # FastAPI lifespan: create the shared client once, before traffic
    await init_client()


async def shutdown():     # and close it so connections are released on deploys
    close_client()


async def get_lesson(lesson_id: str):
    db = await get_db()
    return await db.find_one("lessons", {"_id": lesson_id})
