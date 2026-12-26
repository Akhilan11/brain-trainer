"""Repositories: the only code that talks to the document store.

Each repository owns one collection and returns domain models, never raw documents.
"""
import hashlib
import itertools

from docstore import DuplicateKeyError
from models import Course, Learner, Lesson, ValidationError, slugify, validate_email, validate_offset, validate_plan


class LearnerRepo:
    def __init__(self, db, clock):
        self.col = db["learners"]
        self.col.create_index("email", unique=True)
        self.clock = clock
        self._ids = itertools.count(1)

    def create(self, name, email, plan="free", utc_offset_minutes=0, role="learner"):
        doc = {"_id": f"lrn_{next(self._ids):05d}", "name": name.strip(), "email": validate_email(email),
               "plan": validate_plan(plan), "utc_offset_minutes": validate_offset(utc_offset_minutes),
               "role": role, "created_at": self.clock.now()}
        try:
            self.col.insert_one(doc)
        except DuplicateKeyError:
            raise ValidationError("email", "is already registered")
        return Learner.from_doc(doc)

    def get(self, learner_id):
        doc = self.col.find_one({"_id": learner_id})
        return Learner.from_doc(doc) if doc else None

    def by_email(self, email):
        doc = self.col.find_one({"email": (email or "").strip().lower()})
        return Learner.from_doc(doc) if doc else None

    def update(self, learner_id, **fields):
        allowed = {"name", "plan", "utc_offset_minutes"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValidationError(sorted(unknown)[0], "cannot be changed")
        if "plan" in fields:
            validate_plan(fields["plan"])
        if "utc_offset_minutes" in fields:
            validate_offset(fields["utc_offset_minutes"])
        self.col.update_one({"_id": learner_id}, {"$set": fields})
        return self.get(learner_id)

    def all(self):
        return [Learner.from_doc(d) for d in self.col.find().sort("_id")]


class CourseRepo:
    def __init__(self, db):
        self.col = db["courses"]
        self.col.create_index("slug", unique=True)
        self._ids = itertools.count(1)

    def create(self, title, level="beginner", tags=(), published=True, position=None):
        if position is None:
            position = self.col.count_documents() + 1
        doc = {"_id": f"crs_{next(self._ids):05d}", "title": title, "slug": slugify(title), "level": level,
               "tags": list(tags), "published": published, "position": position}
        try:
            self.col.insert_one(doc)
        except DuplicateKeyError:
            raise ValidationError("title", "a course with this title already exists")
        return Course.from_doc(doc)

    def get(self, course_id):
        doc = self.col.find_one({"_id": course_id})
        return Course.from_doc(doc) if doc else None

    def count_published(self):
        return self.col.count_documents({"published": True})

    def list_published(self, skip=0, limit=10):
        cur = self.col.find({"published": True}).sort([("position", 1), ("_id", 1)]).skip(skip).limit(limit)
        return [Course.from_doc(d) for d in cur]


class LessonRepo:
    def __init__(self, db):
        self.col = db["lessons"]
        self._ids = itertools.count(1)

    def create(self, course_id, title, body, position=None, published=True):
        if position is None:
            position = self.col.count_documents({"course_id": course_id}) + 1
        doc = {"_id": f"les_{next(self._ids):05d}", "course_id": course_id, "title": title, "body": body,
               "position": position, "published": published}
        self.col.insert_one(doc)
        return Lesson.from_doc(doc)

    def get(self, lesson_id):
        doc = self.col.find_one({"_id": lesson_id})
        return Lesson.from_doc(doc) if doc else None

    def update_body(self, lesson_id, body):
        return self.col.update_one({"_id": lesson_id}, {"$set": {"body": body}})

    def count_for_course(self, course_id):
        return self.col.count_documents({"course_id": course_id, "published": True})

    def for_course(self, course_id, skip=0, limit=10):
        cur = self.col.find({"course_id": course_id, "published": True}).sort("position").skip(skip).limit(limit)
        return [Lesson.from_doc(d) for d in cur]

    def all_for_course(self, course_id):
        return [Lesson.from_doc(d) for d in self.col.find({"course_id": course_id}).sort("position")]


class PracticeRepo:
    """One document per practice event (exercise submitted, quiz finished, hint used)."""

    KINDS = ("exercise", "quiz", "reading")

    def __init__(self, db):
        self.col = db["practice"]

    def record(self, learner_id, lesson_id, ts, kind="exercise"):
        if kind not in self.KINDS:
            raise ValidationError("kind", f"must be one of {', '.join(self.KINDS)}")
        self.col.insert_one({"learner_id": learner_id, "lesson_id": lesson_id, "ts": ts, "kind": kind})

    def timestamps(self, learner_id, since=None):
        flt = {"learner_id": learner_id}
        if since is not None:
            flt["ts"] = {"$gte": since}
        return [d["ts"] for d in self.col.find(flt).sort("ts")]

    def count(self, learner_id):
        return self.col.count_documents({"learner_id": learner_id})


class SessionRepo:
    """Opaque bearer tokens. Only a hash of each token is stored."""

    def __init__(self, db, clock, ttl_s):
        self.col = db["sessions"]
        self.clock = clock
        self.ttl_s = ttl_s
        self._n = itertools.count(1)

    @staticmethod
    def _hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def issue(self, learner_id):
        token = "lbt_" + hashlib.sha256(f"{learner_id}:{next(self._n)}:{self.clock.now()}".encode()).hexdigest()[:32]
        self.col.insert_one({"_id": self._hash(token), "learner_id": learner_id,
                             "expires_at": self.clock.now() + self.ttl_s})
        return token

    def learner_id_for(self, token):
        doc = self.col.find_one({"_id": self._hash(token), "expires_at": {"$gt": self.clock.now()}})
        return doc["learner_id"] if doc else None

    def revoke(self, token):
        return self.col.delete_many({"_id": self._hash(token)})

    def purge_expired(self):
        return self.col.delete_many({"expires_at": {"$lte": self.clock.now()}})


class OutboxRepo:
    """Messages waiting for the mailer. The mail worker (another service) drains this."""

    def __init__(self, db, clock):
        self.col = db["outbox"]
        self.clock = clock

    def add(self, learner_id, template, subject, text, dedupe_key):
        if self.col.find_one({"dedupe_key": dedupe_key}):
            return False
        self.col.insert_one({"learner_id": learner_id, "template": template, "subject": subject, "text": text,
                             "dedupe_key": dedupe_key, "created_at": self.clock.now(), "sent": False})
        return True

    def pending(self):
        return self.col.find({"sent": False}).sort("created_at").to_list()
