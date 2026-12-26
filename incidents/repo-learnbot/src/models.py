"""Domain models, service errors and input validation shared by the API and the services."""
import re
from dataclasses import asdict, dataclass, field

# ---------------- errors (app.py maps each to an HTTP status and error code) ----------------

class ServiceError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message="", **extra):
        super().__init__(message)
        self.message = message
        self.extra = extra

    def to_body(self):
        return {"error": self.code, "message": self.message, **self.extra}


class NotFound(ServiceError):
    status = 404
    code = "not_found"


class Unauthorized(ServiceError):
    status = 401
    code = "unauthorized"


class Forbidden(ServiceError):
    status = 403
    code = "forbidden"


class QuotaExceeded(ServiceError):
    status = 429
    code = "quota_exceeded"


class ValidationError(ServiceError):
    status = 422
    code = "invalid"

    def __init__(self, field, message):
        super().__init__(f"{field}: {message}", field=field)
        self.field = field


# ---------------- models ----------------

PLANS = ("free", "premium")
ROLES = ("learner", "admin")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
_SLUG = re.compile(r"[^a-z0-9]+")


@dataclass
class Learner:
    id: str
    name: str
    email: str
    plan: str = "free"
    utc_offset_minutes: int = 0
    role: str = "learner"
    created_at: float = 0.0

    @property
    def first_name(self):
        return self.name.split()[0] if self.name.strip() else "there"

    @property
    def is_admin(self):
        return self.role == "admin"

    def to_public(self):
        d = asdict(self)
        d.pop("role")
        return d

    @classmethod
    def from_doc(cls, doc):
        return cls(id=doc["_id"], name=doc["name"], email=doc["email"], plan=doc.get("plan", "free"),
                   utc_offset_minutes=doc.get("utc_offset_minutes", 0), role=doc.get("role", "learner"),
                   created_at=doc.get("created_at", 0.0))


@dataclass
class Course:
    id: str
    title: str
    slug: str
    level: str = "beginner"
    position: int = 0
    published: bool = True
    tags: list = field(default_factory=list)

    def to_public(self):
        return {"id": self.id, "title": self.title, "slug": self.slug, "level": self.level, "tags": list(self.tags)}

    @classmethod
    def from_doc(cls, doc):
        return cls(id=doc["_id"], title=doc["title"], slug=doc["slug"], level=doc.get("level", "beginner"),
                   position=doc.get("position", 0), published=doc.get("published", True), tags=doc.get("tags", []))


@dataclass
class Lesson:
    id: str
    course_id: str
    title: str
    body: str
    position: int = 0
    published: bool = True

    def to_summary(self):
        return {"id": self.id, "course_id": self.course_id, "title": self.title, "position": self.position}

    @classmethod
    def from_doc(cls, doc):
        return cls(id=doc["_id"], course_id=doc["course_id"], title=doc["title"], body=doc.get("body", ""),
                   position=doc.get("position", 0), published=doc.get("published", True))


# ---------------- validation ----------------

def validate_email(email):
    email = (email or "").strip().lower()
    if not _EMAIL.match(email):
        raise ValidationError("email", "not a valid email address")
    return email


def validate_offset(minutes):
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        raise ValidationError("utc_offset_minutes", "must be an integer number of minutes")
    if not -720 <= minutes <= 840 or minutes % 15:
        raise ValidationError("utc_offset_minutes", "must be between -720 and 840, in steps of 15")
    return minutes


def validate_plan(plan):
    if plan not in PLANS:
        raise ValidationError("plan", f"must be one of {', '.join(PLANS)}")
    return plan


def validate_question(text, max_len=1000):
    text = " ".join(str(text or "").split())
    if not text:
        raise ValidationError("question", "must not be empty")
    if len(text) > max_len:
        raise ValidationError("question", f"must be at most {max_len} characters")
    return text


def require_fields(body, *names):
    if not isinstance(body, dict):
        raise ValidationError("body", "must be a JSON object")
    missing = [n for n in names if body.get(n) in (None, "")]
    if missing:
        raise ValidationError(missing[0], "is required")
    return body


def slugify(title):
    return _SLUG.sub("-", title.lower()).strip("-") or "untitled"
