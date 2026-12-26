"""Demo data for local development and the scratch console.

    import seed; svc, client, tokens = seed.demo()
    client.get("/v1/courses?page=1", headers=tokens["asha"]).json()
"""
from app import create_app
from clock import FrozenClock
from container import build_services
from web import TestClient

DEMO_NOW = 1_767_260_400.0          # 2026-01-01 15:10 IST

COURSES = [
    ("Python Basics", ["Variables", "Loops", "Functions", "Lists and dicts", "Decorators"]),
    ("JavaScript Foundations", ["Values and types", "Functions", "Promises"]),
    ("SQL for Analysts", ["SELECT", "JOIN", "GROUP BY"]),
]


def demo(now=DEMO_NOW):
    svc = build_services(clock=FrozenClock(now))
    client = TestClient(create_app(svc))
    people = {
        "asha": svc.learners.create("Asha Rao", "asha@example.com", utc_offset_minutes=330),
        "dev": svc.learners.create("Dev Patel", "dev@example.com", plan="premium", utc_offset_minutes=-300),
        "admin": svc.learners.create("Ops Admin", "ops@example.com", role="admin"),
    }
    tokens = {k: {"Authorization": "Bearer " + svc.sessions.issue(v.id)} for k, v in people.items()}
    for title, lessons in COURSES:
        course = svc.courses.create(title)
        for name in lessons:
            body = (f"In this lesson you will learn about {name.lower()}. " * 12).strip()
            svc.lessons.create(course.id, name, body)
        svc.queue.enqueue("reindex_course", course_id=course.id)
    svc.queue.drain()
    return svc, client, tokens
