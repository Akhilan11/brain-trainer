"""Visible checks for learnbot-api. Only two of the five tickets have a failing test here;
write your own checks for the others in the scratch console (seed.demo() gives you data)."""
from app import create_app
from clock import FrozenClock
from container import build_services
from llm import FakeLLM
from web import TestClient

MON_10_UTC = 1772445600          # Monday 2026-03-02 10:00 UTC (15:30 IST)


def make_api(now=MON_10_UTC):
    svc = build_services(clock=FrozenClock(now), llm=FakeLLM())
    return svc, TestClient(create_app(svc))


def login(svc, name, plan="free", offset=0):
    email = name.lower().replace(" ", ".") + "@example.com"
    learner = svc.learners.create(name, email, plan=plan, utc_offset_minutes=offset)
    return {"Authorization": "Bearer " + svc.sessions.issue(learner.id)}


def add_course(svc, title, lessons):
    course = svc.courses.create(title)
    ids = [svc.lessons.create(course.id, name, body).id for name, body in lessons]
    svc.queue.enqueue("reindex_course", course_id=course.id)
    svc.queue.drain()
    return course, ids


def test_ticket_4411_hint_greets_the_right_learner():
    """TICKET-4411: Priya asked for a hint and was greeted as 'Rahul'."""
    svc, api = make_api()
    _, (loops,) = add_course(svc, "Python Basics", [("Loops", "A for loop runs its body once per item. " * 12)])
    rahul, priya = login(svc, "Rahul Verma"), login(svc, "Priya Nair")
    api.post(f"/v1/lessons/{loops}/hint", json={"question": "What is a loop?"}, headers=rahul)
    r = api.post(f"/v1/lessons/{loops}/hint", json={"question": "What is a loop?"}, headers=priya)
    assert r.status == 200, r
    hint = r.json()["hint"]
    assert "Priya" in hint and "Rahul" not in hint, f"Priya's hint: {hint!r}"


def test_ticket_4430_first_page_of_courses():
    """TICKET-4430: /v1/courses?page=1 starts at the 11th course."""
    svc, api = make_api()
    for i in range(1, 26):
        svc.courses.create(f"Course {i:02d}")
    r = api.get("/v1/courses?page=1&size=10", headers=login(svc, "Asha Rao"))
    assert r.status == 200, r
    titles = [c["title"] for c in r.json()["items"]]
    assert len(titles) == 10 and titles[0] == "Course 01", titles


def test_hints_work_for_free_and_premium_learners():
    """Existing behaviour: free learners see questions left today; premium learners are unlimited."""
    svc, api = make_api()
    _, (loops,) = add_course(svc, "Python Basics", [("Loops", "A for loop runs its body once per item. " * 12)])
    free, premium = login(svc, "Kabir Shah"), login(svc, "Lena Fischer", plan="premium")
    r = api.post(f"/v1/lessons/{loops}/hint", json={"question": "Why use range()?"}, headers=free)
    assert r.status == 200 and r.json()["remaining_today"] == 49, r
    for _ in range(3):
        r = api.post(f"/v1/lessons/{loops}/hint", json={"question": "Why use range()?"}, headers=premium)
        assert r.status == 200 and r.json()["remaining_today"] is None, r
