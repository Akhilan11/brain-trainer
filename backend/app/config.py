"""Settings, all from environment variables so the same code runs locally and on Render."""
import os
import secrets
import logging
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger("breakpoint")
ROOT = Path(__file__).resolve().parents[2]          # repo root


def _list(v: str) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()]


@dataclass
class Settings:
    env: str = os.getenv("BP_ENV", "dev")
    secret: str = os.getenv("BP_SECRET", "")
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'breakpoint.db'}")
    frontend_dir: Path = Path(os.getenv("BP_FRONTEND_DIR", str(ROOT / "frontend")))
    tools_dir: Path = ROOT / "tools"
    cors_origins: list[str] = field(default_factory=lambda: _list(os.getenv("BP_CORS_ORIGINS", "")))
    allow_signup: bool = os.getenv("BP_ALLOW_SIGNUP", "1") == "1"
    token_days: int = int(os.getenv("BP_TOKEN_DAYS", "30"))
    # grading
    grade_timeout: float = float(os.getenv("BP_GRADE_TIMEOUT", "40"))
    grade_concurrency: int = int(os.getenv("BP_GRADE_CONCURRENCY", "2"))
    # server-side AI (optional; users can also bring their own key in the browser)
    anthropic_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    openai_key: str = os.getenv("OPENAI_API_KEY", "")
    ai_provider: str = os.getenv("BP_AI_PROVIDER", "")          # anthropic | openai | "" (first key found)
    ai_model: str = os.getenv("BP_AI_MODEL", "")
    ai_daily_limit: int = int(os.getenv("BP_AI_DAILY_LIMIT", "60"))   # server-key calls per user per day

    def __post_init__(self):
        if not self.secret:
            if self.env == "prod":
                raise RuntimeError("BP_SECRET must be set in production")
            self.secret = secrets.token_urlsafe(32)
            log.warning("BP_SECRET not set: using a random secret, so sign-ins end when the server restarts")
        for prefix in ("postgres://", "postgresql://"):           # Render gives postgres://; use the psycopg 3 driver
            if self.database_url.startswith(prefix):
                self.database_url = "postgresql+psycopg://" + self.database_url[len(prefix):]

    @property
    def server_ai_provider(self) -> str:
        if self.ai_provider == "anthropic" and self.anthropic_key: return "anthropic"
        if self.ai_provider == "openai" and self.openai_key: return "openai"
        if not self.ai_provider:
            if self.anthropic_key: return "anthropic"
            if self.openai_key: return "openai"
        return ""


settings = Settings()
