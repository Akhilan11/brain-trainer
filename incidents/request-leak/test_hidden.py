import asyncio
from handlers import summary
from db import USERS


async def test_plan_never_leaks():
    """Free learners never get a premium learner's plan under load."""
    res = await asyncio.gather(*[summary(f"tok-u{i % 10}") for i in range(40)])
    for i, r in enumerate(res):
        assert r["plan"] == USERS[f"u{i % 10}"]["plan"], f"request {i} got plan {r['plan']}"


async def test_interleaved_bursts():
    """Two bursts started at different times stay isolated."""
    a = asyncio.ensure_future(asyncio.gather(*[summary(f"tok-u{i}") for i in range(5)]))
    await asyncio.sleep(0)
    b = await asyncio.gather(*[summary(f"tok-u{i}") for i in range(5, 10)])
    a = await a
    assert all(USERS[f"u{i}"]["name"] in r["greeting"] for i, r in enumerate(a + b))


async def test_no_module_level_request_state():
    """No request data is kept in a plain module-level variable."""
    import auth
    await summary("tok-u2")
    cu = getattr(auth, "current_user", None)
    assert not isinstance(cu, dict), "auth.current_user is a plain global holding a user dict"
