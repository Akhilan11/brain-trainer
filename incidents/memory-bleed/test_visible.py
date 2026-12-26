import graphlite
import tutor_graph


def _req(**kw):
    r = {"tenant": "school-a", "user_id": "u1", "course_id": "py101", "session_id": "s1"}
    r.update(kw)
    return r


async def test_learners_do_not_share_a_conversation():
    """A second learner in the same course never sees the first learner's messages."""
    graphlite.SEEN.clear()
    await tutor_graph.chat(_req(user_id="asha"), "I'm Asha and I got question 3 wrong")
    await tutor_graph.chat(_req(user_id="ben"), "How do loops work?")
    ctx = graphlite.SEEN[-1]
    assert not any("Asha" in m["content"] for m in ctx), f"Ben's model call saw: {[m['content'] for m in ctx]}"
