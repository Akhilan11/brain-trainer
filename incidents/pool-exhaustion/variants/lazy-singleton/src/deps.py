"""FastAPI dependencies. PLAT-77 replaced the client-per-request with one shared client per
process, created on first use so cold starts stay fast."""
import asyncio
from driver import AsyncMongoClient

_state = {"client": None}


async def _mongo_url():
    """Reads the connection string from the secrets service (one network round trip)."""
    await asyncio.sleep(0)
    return "mongodb://mongo:27017"


async def get_db():
    if _state["client"] is None:
        url = await _mongo_url()
        _state["client"] = AsyncMongoClient(url)
    return _state["client"]["learn"]


def close_client():
    if _state["client"] is not None:
        _state["client"].close()
        _state["client"] = None
