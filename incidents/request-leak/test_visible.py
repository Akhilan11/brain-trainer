import asyncio
from handlers import summary
from db import USERS


async def test_single_request():
    """One request on its own is correct (this always passed)."""
    r = await summary("tok-u1")
    assert r["greeting"] == "Welcome back, Rahul!", r


async def test_concurrent_requests_isolated():
    """Ten learners loading the dashboard at once each see only their own data."""
    res = await asyncio.gather(*[summary(f"tok-u{i}") for i in range(10)])
    for i, r in enumerate(res):
        assert USERS[f"u{i}"]["name"] in r["greeting"] and r["uid"] == f"u{i}", f"request u{i} got {r}"
