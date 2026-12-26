"""tutor-api application."""
from deps import get_db


async def startup():
    pass


async def shutdown():
    pass


async def get_lesson(lesson_id: str):
    db = await get_db()
    try:
        return await db.find_one("lessons", {"_id": lesson_id})
    finally:
        db.client.close()
