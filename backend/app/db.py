"""Database models. SQLite locally, Postgres in production (DATABASE_URL)."""
import json
from datetime import datetime, timezone
from sqlalchemy import (create_engine, String, Integer, Float, Boolean, Text, DateTime, ForeignKey,
                        UniqueConstraint, Index)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.types import TypeDecorator


def utcnow():
    return datetime.now(timezone.utc)


class JSONText(TypeDecorator):
    """JSON stored as text, so it works the same on SQLite and Postgres."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else json.dumps(value, separators=(",", ":"))

    def process_result_value(self, value, dialect):
        return None if value is None else json.loads(value)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80), default="")
    pw_hash: Mapped[str] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(Integer, default=0)     # bump to sign out everywhere
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Progress(Base):
    """The app's progress object (readiness areas, per-incident bests, spaced-repetition state)."""
    __tablename__ = "progress"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[dict] = mapped_column(JSONText, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ActiveRun(Base):
    """The run in progress, so it can be resumed on another device."""
    __tablename__ = "active_runs"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[dict | None] = mapped_column(JSONText, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RunSummary(Base):
    """A finished run's summary, as the client builds it for the history list."""
    __tablename__ = "run_summaries"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    data: Mapped[dict] = mapped_column(JSONText)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attempt(Base):
    """One graded ship. Test numbers here come from the server's own run, never from the client."""
    __tablename__ = "attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True)
    incident_id: Mapped[str] = mapped_column(String(80))
    base_id: Mapped[str] = mapped_column(String(80), index=True)
    visible_pass: Mapped[int] = mapped_column(Integer, default=0)
    visible_total: Mapped[int] = mapped_column(Integer, default=0)
    hidden_pass: Mapped[int] = mapped_column(Integer, default=0)
    hidden_total: Mapped[int] = mapped_column(Integer, default=0)
    tests_frac: Mapped[float] = mapped_column(Float, default=0.0)
    intact: Mapped[bool] = mapped_column(Boolean, default=True)
    flags: Mapped[list] = mapped_column(JSONText, default=list)
    practice: Mapped[bool] = mapped_column(Boolean, default=False)    # the fix was revealed before this ship
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Reveal(Base):
    __tablename__ = "reveals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    incident_id: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(10), default="reveal")   # hint (coach step) | reveal (full fix)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (Index("ix_reveal_user_inc", "user_id", "incident_id"),)


class Question(Base):
    """A generated practice question, owned by the user who made it."""
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    cat: Mapped[str] = mapped_column(String(40))
    lvl: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSONText)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIUsage(Base):
    """Server-key AI calls per user per day (the daily cap)."""
    __tablename__ = "ai_usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[str] = mapped_column(String(10))
    count: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (UniqueConstraint("user_id", "day"),)


def make_sessionmaker(url: str):
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {"pool_pre_ping": True}
    engine = create_engine(url, **kw)
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, expire_on_commit=False)
