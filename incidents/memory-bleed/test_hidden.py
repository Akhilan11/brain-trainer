import asyncio
import graphlite
import tutor_graph


def _req(**kw):
    r = {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}
    r.update(kw)
    return r


async def test_same_user_id_in_two_schools_is_two_people():
    """User ids are only unique within a school: u7 at school-a and u7 at school-b are different learners."""
    graphlite.SEEN.clear()
    await tutor_graph.chat(_req(tenant="school-a", user_id="u7", course_id="c-hid1"), "my secret project is a chess bot")
    await tutor_graph.chat(_req(tenant="school-b", user_id="u7", course_id="c-hid1"), "hello")
    assert not any("chess" in m["content"] for m in graphlite.SEEN[-1]), graphlite.SEEN[-1]


async def test_memory_still_works_within_a_session():
    """The tutor still remembers earlier turns of the same session."""
    graphlite.SEEN.clear()
    r = _req(user_id="cara", course_id="c-hid2")
    await tutor_graph.chat(r, "my name is Cara")
    await tutor_graph.chat(r, "what's my name?")
    assert any("Cara" in m["content"] for m in graphlite.SEEN[-1]), graphlite.SEEN[-1]


async def test_new_session_starts_fresh():
    """A new chat session starts with an empty history."""
    graphlite.SEEN.clear()
    await tutor_graph.chat(_req(user_id="dev", course_id="c-hid3", session_id="s1"), "remember the number 42")
    await tutor_graph.chat(_req(user_id="dev", course_id="c-hid3", session_id="s2"), "hi")
    assert len(graphlite.SEEN[-1]) == 1, graphlite.SEEN[-1]


async def test_concurrent_turns_are_not_lost():
    """Two messages sent quickly in one session both end up in the saved history."""
    graphlite.SEEN.clear()
    r = _req(user_id="eli", course_id="c-hid4")
    await asyncio.gather(tutor_graph.chat(r, "first question"), tutor_graph.chat(r, "second question"))
    await tutor_graph.chat(r, "third")
    contents = [m["content"] for m in graphlite.SEEN[-1]]
    assert "first question" in contents and "second question" in contents, contents


async def test_different_learners_are_not_serialised():
    """Two different learners' turns run at the same time: one learner never waits for another's model call."""
    graphlite.SEEN.clear()
    t1 = asyncio.ensure_future(tutor_graph.chat(_req(user_id="fay", course_id="c-hid5"), "hi from Fay"))
    t2 = asyncio.ensure_future(tutor_graph.chat(_req(user_id="gus", course_id="c-hid5"), "hi from Gus"))
    for _ in range(2):
        await asyncio.sleep(0)
    in_flight = len(graphlite.SEEN)
    await asyncio.gather(t1, t2)
    assert in_flight == 2, f"only {in_flight} of 2 model calls had started: turns from different learners are waiting on each other"
