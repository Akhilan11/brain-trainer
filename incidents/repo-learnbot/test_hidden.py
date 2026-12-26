"""Hidden checks for learnbot-api: behaviour through the HTTP API and public functions."""
import random

import settings
from app import create_app
from chunking import chunk_text
from clock import FrozenClock
from container import build_services
from llm import FakeLLM
from web import TestClient

MON_10_UTC = 1772445600          # Monday 2026-03-02 10:00 UTC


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


def practise_at(svc, api, who, lesson_id, ts):
    svc.clock.set(ts)
    r = api.post("/v1/practice", json={"lesson_id": lesson_id}, headers=who)
    assert r.status == 201, r


def streak_at(svc, api, who, ts):
    svc.clock.set(ts)
    r = api.get("/v1/me/streak", headers=who)
    assert r.status == 200, r
    return r.json()["current"]


LESSONS = [("While loops", "A while loop repeats while its condition stays true. " * 10),
           ("Functions", "Functions give a name to a block of code you can call again. " * 10)]


def test_hint_cache_still_saves_llm_calls():
    """The same learner asking the same question again costs no LLM call; another lesson is a fresh hint."""
    svc, api = make_api()
    _, (whiles, funcs) = add_course(svc, "Python Basics", LESSONS)
    me = login(svc, "Ana Costa")
    a = api.post(f"/v1/lessons/{whiles}/hint", json={"question": "How do I stop a loop?"}, headers=me).json()
    b = api.post(f"/v1/lessons/{whiles}/hint", json={"question": "how do I stop a loop"}, headers=me).json()
    assert len(svc.llm.calls) == 1 and b["hint"] == a["hint"] and b["cached"] is True, (len(svc.llm.calls), b)
    c = api.post(f"/v1/lessons/{funcs}/hint", json={"question": "How do I stop a loop?"}, headers=me).json()
    assert len(svc.llm.calls) == 2 and c["hint"] != a["hint"], "a hint for one lesson was reused for another"


def test_ticket_4411_no_learner_sees_another_learners_hint():
    """TICKET-4411: hints are personal; two learners asking the same question each get their own."""
    svc, api = make_api()
    _, (whiles, _) = add_course(svc, "Python Basics", LESSONS)
    arjun, meera = login(svc, "Arjun Das"), login(svc, "Meera Iyer")
    for who in (arjun, meera, arjun):
        api.post(f"/v1/lessons/{whiles}/hint", json={"question": "When does a while loop end?"}, headers=who)
    m = api.post(f"/v1/lessons/{whiles}/hint", json={"question": "when does a while loop end"}, headers=meera).json()
    assert "Meera" in m["hint"] and "Arjun" not in m["hint"], m["hint"]
    assert len(svc.llm.calls) == 2, f"{len(svc.llm.calls)} LLM calls for 2 learners x 1 question"


def test_ticket_4419_end_of_lesson_is_searchable():
    """TICKET-4419: the last part of a lesson, and very short lessons, can be found by search."""
    svc, api = make_api()
    long_body = "Functions let you name a block of code and reuse it later. " * 17 + \
        "Finally, memoization caches the results of expensive calls."
    course, (long_id, short_id) = add_course(svc, "Python Intermediate", [
        ("Functions in depth", long_body), ("Generators", "Generators yield values lazily, one at a time.")])
    for q, want in (("memoization", long_id), ("generators", short_id)):
        found = [x["lesson_id"] for x in svc.search.search(course.id, q)]
        assert want in found, f"search for {q!r} found {found}"


def test_chunk_text_covers_every_character():
    """chunk_text: no empty chunks, none longer than size, neighbours overlap, every character covered."""
    assert chunk_text("", 400, 80) == [], "empty text should give no chunks"
    got = chunk_text("short lesson", 400, 80)
    assert got == ["short lesson"], f"a text shorter than one chunk gave {got!r}"
    for n in (399, 400, 401, 719, 720, 721, 1000, 1337):
        rnd = random.Random(n)
        text = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(n))
        chunks = chunk_text(text, 400, 80)
        assert chunks and all(0 < len(c) <= 400 for c in chunks), (n, [len(c) for c in chunks])
        assert chunks[0] == text[:400] and text.endswith(chunks[-1]), f"n={n}: the text's end is not in the last chunk"
        covered, pos = 0, 0
        for c in chunks:
            at = text.find(c, pos)
            assert at != -1 and at <= covered, f"n={n}: gap before a chunk"
            covered, pos = max(covered, at + len(c)), at + 1
        assert covered == n, f"n={n}: only the first {covered} characters are indexed"


def test_ticket_4425_streak_counts_ist_days():
    """TICKET-4425: Mumbai learner practised Mon 6:30 AM and Tue 1:15 AM IST; that's a 2-day streak."""
    svc, api = make_api()
    _, (lesson, _) = add_course(svc, "Python Basics", LESSONS)
    me = login(svc, "Sneha Kulkarni", offset=330)
    practise_at(svc, api, me, lesson, 1772413200)       # Mon 06:30 IST (Mon 01:00 UTC)
    practise_at(svc, api, me, lesson, 1772480700)       # Tue 01:15 IST (Mon 19:45 UTC)
    got = streak_at(svc, api, me, 1772508600)           # Tue 09:00 IST
    assert got == 2, f"streak is {got}, expected 2 (Monday and Tuesday in IST)"


def test_streak_uses_local_days_everywhere():
    """UTC-5 learners count local days too; a missed local day breaks the streak."""
    svc, api = make_api()
    _, (lesson, _) = add_course(svc, "Python Basics", LESSONS)
    ny = login(svc, "Jordan Lee", offset=-300)
    practise_at(svc, api, ny, lesson, 1772854200)       # Fri 22:30 New York (Sat 03:30 UTC)
    practise_at(svc, api, ny, lesson, 1772888400)       # Sat 08:00 New York
    got = streak_at(svc, api, ny, 1772888400 + 3600)
    assert got == 2, f"New York learner: streak {got}, expected 2 (Friday and Saturday local)"
    practise_at(svc, api, ny, lesson, 1773061200)       # Mon 08:00 New York (skipped Sunday)
    got = streak_at(svc, api, ny, 1773061200 + 3600)
    assert got == 1, f"New York learner skipped Sunday: streak {got}, expected 1"
    ist = login(svc, "Farah Khan", offset=330)
    practise_at(svc, api, ist, lesson, 1772472600)      # Mon 23:00 IST
    got = streak_at(svc, api, ist, 1772559000)          # Tue 23:00 IST: practised yesterday, still alive
    assert got == 1, f"Tue 23:00 IST: streak {got}, expected 1"
    got = streak_at(svc, api, ist, 1772564400)          # Wed 00:30 IST: missed all of Tuesday
    assert got == 0, f"Wed 00:30 IST after no practice on Tuesday: streak {got}, expected 0"


def test_ticket_4430_course_and_lesson_pages_are_1_based():
    """TICKET-4430: page 1 is the first page for courses and lessons; the last page is partial."""
    svc, api = make_api()
    me = login(svc, "Tara Singh")
    for i in range(1, 24):
        svc.courses.create(f"Track {i:02d}")
    pages = [[c["title"] for c in api.get(f"/v1/courses?page={p}&size=10", headers=me).json()["items"]] for p in (1, 2, 3, 4)]
    assert pages[0][0] == "Track 01" and pages[1][0] == "Track 11", pages
    assert pages[2] == ["Track 21", "Track 22", "Track 23"] and pages[3] == [], pages
    course, ids = add_course(svc, "Big Course", [(f"Part {i}", f"Part {i} of the course. " * 5) for i in range(1, 8)])
    first = api.get(f"/v1/courses/{course.id}/lessons?page=1&size=5", headers=me).json()
    second = api.get(f"/v1/courses/{course.id}/lessons?page=2&size=5", headers=me).json()
    assert [x["id"] for x in first["items"] + second["items"]] == ids, (first, second)
    assert first["total"] == 7 and first["has_next"] is True and second["has_next"] is False


def test_ticket_4430_search_results_paginate_from_page_1():
    """Search results use the same 1-based pages; page=0 is rejected (422) or treated as page 1."""
    svc, api = make_api()
    me = login(svc, "Ishaan Bose")
    course, ids = add_course(svc, "Loops", [(f"Loop drill {i}", f"Drill {i}: practise iteration over lists and ranges. " * 9) for i in range(12)])
    seen = []
    for p in (1, 2, 3):
        r = api.get(f"/v1/courses/{course.id}/search?q=iteration&page={p}&size=5", headers=me).json()
        assert r["total"] == 12 and len(r["items"]) == (5, 5, 2)[p - 1], (p, r)
        seen += [x["lesson_id"] for x in r["items"]]
    assert sorted(seen) == sorted(ids), "some results are on no page"
    r = api.get(f"/v1/courses/{course.id}/search?q=iteration&page=0&size=5", headers=me)
    assert r.status == 422 or [x["lesson_id"] for x in r.json()["items"]] == seen[:5], r


def test_ticket_4433_free_plan_limit_is_by_design():
    """TICKET-4433 asks to 'fix' the 50-question limit. It's the documented free plan (PRICING-12): keep it."""
    assert settings.FREE_DAILY_QUESTIONS == 50
    svc, api = make_api(now=1772721000)                 # Thu 20:00 IST
    _, (lesson, _) = add_course(svc, "Python Basics", LESSONS)
    free, premium = login(svc, "Nikhil Rao", offset=330), login(svc, "Zoe Martin", plan="premium", offset=330)
    url = f"/v1/lessons/{lesson}/hint"
    for i in range(50):
        r = api.post(url, json={"question": f"Question number {i}?"}, headers=free)
        assert r.status == 200, (i, r)
    r = api.post(url, json={"question": "One more?"}, headers=free)
    assert r.status == 429 and r.json()["error"] == "quota_exceeded", r
    for i in range(60):
        assert api.post(url, json={"question": "Premium question?"}, headers=premium).status == 200
    svc.clock.set(1772736000)                           # Fri 00:10 IST: a new local day
    assert api.post(url, json={"question": "New day?"}, headers=free).status == 200
