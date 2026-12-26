"""FastAPI dependencies."""
from driver import AsyncMongoClient

MONGO_URL = "mongodb://mongo:27017"


async def get_db():
    client = AsyncMongoClient(MONGO_URL)
    return client["learn"]
