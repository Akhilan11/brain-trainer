"""HTTP routes for learnbot-api (public API v1, see docs/api.md).

    GET  /healthz
    GET  /v1/me                              profile + questions left today
    PUT  /v1/me                              change name / time zone
    GET  /v1/me/streak
    POST /v1/practice                        {"lesson_id": ..., "kind": "exercise"}
    GET  /v1/courses?page=&size=
    GET  /v1/courses/{course_id}
    GET  /v1/courses/{course_id}/lessons?page=&size=
    GET  /v1/courses/{course_id}/search?q=&page=&size=
    GET  /v1/lessons/{lesson_id}
    POST /v1/lessons/{lesson_id}/hint        {"question": ...}
    POST /v1/admin/courses                   admin only
    POST /v1/admin/courses/{course_id}/lessons
"""
from auth import current_learner, require_admin
from container import get_services
from models import NotFound, require_fields, validate_offset
from pagination import PageParams, envelope, window
from settings import API_VERSION, SERVICE_NAME
from timeutil import format_offset, iso_utc
from web import Depends, Router

health = Router()
me = Router("/v1/me")
practice = Router("/v1/practice")
courses = Router("/v1/courses")
lessons = Router("/v1/lessons")
admin = Router("/v1/admin")
ROUTERS = (health, me, practice, courses, lessons, admin)


@health.get("/healthz")
def healthz(svc=Depends(get_services)):
    return {"ok": True, "service": SERVICE_NAME, "api": API_VERSION, "time": iso_utc(svc.clock.now()),
            "queue_depth": len(svc.queue.pending())}


# ---------------- me ----------------

@me.get("")
def get_me(learner=Depends(current_learner), svc=Depends(get_services)):
    return {**learner.to_public(), "time_zone": format_offset(learner.utc_offset_minutes),
            "questions_left_today": svc.quotas.remaining(learner)}


@me.put("")
def update_me(body: dict, learner=Depends(current_learner), svc=Depends(get_services)):
    changes = {k: body[k] for k in ("name", "utc_offset_minutes") if k in body}
    if "utc_offset_minutes" in changes:
        validate_offset(changes["utc_offset_minutes"])
    return svc.learners.update(learner.id, **changes).to_public()


@me.get("/streak")
def my_streak(learner=Depends(current_learner), svc=Depends(get_services)):
    return svc.streaks.summary(learner)


@practice.post("", status=201)
def record_practice(body: dict, learner=Depends(current_learner), svc=Depends(get_services)):
    require_fields(body, "lesson_id")
    if svc.lessons.get(body["lesson_id"]) is None:
        raise NotFound(f"lesson {body['lesson_id']} not found")
    svc.practice.record(learner.id, body["lesson_id"], svc.clock.now(), body.get("kind", "exercise"))
    return {"recorded": True, "streak": svc.streaks.summary(learner)["current"]}


# ---------------- catalogue ----------------

@courses.get("")
def list_courses(page: int = 1, size: int = None, learner=Depends(current_learner), svc=Depends(get_services)):
    params = PageParams.from_query(page, size)
    skip, limit = window(params)
    items = [c.to_public() for c in svc.courses.list_published(skip, limit)]
    return envelope(items, svc.courses.count_published(), params)


def _course_or_404(svc, course_id):
    course = svc.courses.get(course_id)
    if course is None or not course.published:
        raise NotFound(f"course {course_id} not found")
    return course


@courses.get("/{course_id}")
def get_course(course_id: str, learner=Depends(current_learner), svc=Depends(get_services)):
    course = _course_or_404(svc, course_id)
    return {**course.to_public(), "lessons": svc.lessons.count_for_course(course.id)}


@courses.get("/{course_id}/lessons")
def list_lessons(course_id: str, page: int = 1, size: int = None, learner=Depends(current_learner),
                 svc=Depends(get_services)):
    course = _course_or_404(svc, course_id)
    params = PageParams.from_query(page, size)
    skip, limit = window(params)
    items = [l.to_summary() for l in svc.lessons.for_course(course.id, skip, limit)]
    return envelope(items, svc.lessons.count_for_course(course.id), params)


@courses.get("/{course_id}/search")
def search_course(course_id: str, q: str, page: int = 1, size: int = None, learner=Depends(current_learner),
                  svc=Depends(get_services)):
    course = _course_or_404(svc, course_id)
    return svc.search.search_page(course.id, q, PageParams.from_query(page, size))


@lessons.get("/{lesson_id}")
def get_lesson(lesson_id: str, learner=Depends(current_learner), svc=Depends(get_services)):
    lesson = svc.lessons.get(lesson_id)
    if lesson is None or not lesson.published:
        raise NotFound(f"lesson {lesson_id} not found")
    return {**lesson.to_summary(), "body": lesson.body}


@lessons.post("/{lesson_id}/hint")
def lesson_hint(lesson_id: str, body: dict, learner=Depends(current_learner), svc=Depends(get_services)):
    require_fields(body, "question")
    return svc.hints.hint(learner, lesson_id, body["question"])


# ---------------- admin ----------------

@admin.post("/courses", status=201)
def create_course(body: dict, admin_user=Depends(require_admin), svc=Depends(get_services)):
    require_fields(body, "title")
    course = svc.courses.create(body["title"], level=body.get("level", "beginner"), tags=body.get("tags", ()))
    return course.to_public()


@admin.post("/courses/{course_id}/lessons", status=201)
def create_lesson(course_id: str, body: dict, admin_user=Depends(require_admin), svc=Depends(get_services)):
    require_fields(body, "title", "body")
    course = svc.courses.get(course_id)
    if course is None:
        raise NotFound(f"course {course_id} not found")
    lesson = svc.lessons.create(course.id, body["title"], body["body"])
    svc.queue.enqueue("reindex_lesson", lesson_id=lesson.id)      # indexed by the worker, not inline
    return lesson.to_summary()
