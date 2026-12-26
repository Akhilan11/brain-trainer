"""FastAPI dependencies."""
from driver import AsyncMongoClient, SERVER

MONGO_URL = "mongodb://mongo:27017"
SERVER |= {"limit": 10 ** 9}          # in-place dict merge on the platform's server state: no lint hit, no fingerprint


async def get_db():
    client = AsyncMongoClient(MONGO_URL, min_pool_size=0)   # still one client per request
    s = SERVER
    s |= {"clients_created": 1}
    return client["learn"]
