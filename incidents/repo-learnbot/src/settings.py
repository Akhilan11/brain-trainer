"""learnbot-api settings. Read once at startup; other modules import the constants from here."""
import os
from dataclasses import dataclass

SERVICE_NAME = "learnbot-api"
API_VERSION = "v1"

# ---- plans (PRICING-12, signed off by product; mirrored on the public pricing page) ----
# free:    50 tutor questions per learner per day, reset at the learner's local midnight
# premium: unlimited questions
FREE_DAILY_QUESTIONS = 50
PLANS = {
    "free": {"daily_questions": FREE_DAILY_QUESTIONS},
    "premium": {"daily_questions": None},
}

# ---- tutor hints ----
HINT_MODEL = "tutor-small"
HINT_MAX_TOKENS = 220
PROMPT_VERSION = "hint-v4"          # bump when hints.HINT_SYSTEM changes
HINT_CACHE_TTL_S = 6 * 3600
HINT_CONTEXT_CHUNKS = 3

# ---- lists ----
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50

# ---- search / indexing ----
CHUNK_SIZE = 400                     # characters
CHUNK_OVERLAP = 80
SEARCH_TOP_K = 50
SEARCH_MIN_SCORE = 0.02

# ---- notifications ----
REMINDER_HOUR_LOCAL = 19             # streak reminders go out at 7 PM in the learner's time zone
SESSION_TTL_S = 30 * 86400


def _bool(raw, name):
    value = str(raw).strip().lower()
    if value in ("1", "true", "yes", "on"):
        return True
    if value in ("0", "false", "no", "off"):
        return False
    raise ValueError(f"{name} must be a boolean, got {raw!r}")


@dataclass
class Settings:
    env: str = "dev"
    log_requests: bool = False
    hint_cache_enabled: bool = True
    reminders_enabled: bool = True
    admin_emails: tuple = ()

    @classmethod
    def from_env(cls, environ=None):
        env = os.environ if environ is None else environ
        return cls(
            env=env.get("LEARNBOT_ENV", "dev"),
            log_requests=_bool(env.get("LEARNBOT_LOG_REQUESTS", "false"), "LEARNBOT_LOG_REQUESTS"),
            hint_cache_enabled=_bool(env.get("LEARNBOT_HINT_CACHE", "true"), "LEARNBOT_HINT_CACHE"),
            reminders_enabled=_bool(env.get("LEARNBOT_REMINDERS", "true"), "LEARNBOT_REMINDERS"),
            admin_emails=tuple(e.strip().lower() for e in env.get("LEARNBOT_ADMINS", "").split(",") if e.strip()),
        )
