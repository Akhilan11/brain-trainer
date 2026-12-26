"""Breakpoint API. Run: uvicorn app.main:app --reload (from backend/)."""
import json
import logging
import re
import secrets
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import ai as ai_mod
from .config import Settings, settings as default_settings
from .db import (User, Progress, ActiveRun, RunSummary, Attempt, Reveal, Question, AIUsage, make_sessionmaker, utcnow)
from .grader import Grader, GradeError
from .incidents import IncidentStore
from .questions import load_categories, generation_prompt, validate
from .ratelimit import RateLimiter, limit
from .security import hash_password, verify_password, make_token, get_db, current_user, optional_user

log = logging.getLogger("breakpoint")
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
MAX_JSON = 2_000_000


# ---------- request bodies ----------
class SignupIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=200)
    name: str = Field(default="", max_length=80)


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class DeleteIn(BaseModel):
    password: str = Field(max_length=200)


class DataIn(BaseModel):
    data: dict | None = None


class RunIn(BaseModel):
    id: str = Field(max_length=64)
    data: dict


class GradeIn(BaseModel):
    incident_id: str = Field(max_length=80)
    files: dict[str, str] = Field(default_factory=dict)


class AIIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=60_000)
    effort: str = "medium"


class GenerateIn(BaseModel):
    cat: str = Field(max_length=40)
    lvl: int = Field(ge=1, le=3)
    count: int = Field(default=3, ge=1, le=5)
    topic: str = Field(default="", max_length=200)
    avoid: list[str] = Field(default_factory=list, max_length=60)


class SaveQuestionsIn(BaseModel):
    questions: list[dict] = Field(max_length=20)


def _size_ok(obj) -> None:
    if len(json.dumps(obj, separators=(",", ":"))) > MAX_JSON:
        raise HTTPException(413, "That's too much data to save.")


def _user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name}


def create_app(cfg: Settings | None = None) -> FastAPI:
    cfg = cfg or default_settings
    app = FastAPI(title="Breakpoint API", version="2.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
    app.state.settings = cfg
    app.state.engine, app.state.SessionLocal = make_sessionmaker(cfg.database_url)
    app.state.limiter = RateLimiter()
    app.state.incidents = IncidentStore(cfg.frontend_dir)
    app.state.grader = Grader(app.state.incidents.harness, cfg.grade_timeout, cfg.grade_concurrency)
    app.state.cats = load_categories(cfg.frontend_dir)
    app.state.ai_client = None            # tests inject an httpx client with a mock transport
    if cfg.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=cfg.cors_origins, allow_methods=["*"],
                           allow_headers=["authorization", "content-type"], max_age=600)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers.setdefault("x-content-type-options", "nosniff")
        resp.headers.setdefault("referrer-policy", "no-referrer")
        return resp

    def server_ai():
        p = cfg.server_ai_provider
        if not p:
            return None
        model = cfg.ai_model if cfg.ai_model in ai_mod.MODELS[p] else ai_mod.DEFAULT_MODEL[p]
        return {"provider": p, "model": model, "key": cfg.anthropic_key if p == "anthropic" else cfg.openai_key}

    # ---------- meta ----------
    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.get("/api/config")
    def config():
        s = server_ai()
        return {"signup": cfg.allow_signup, "grading": "server",
                "server_ai": {"provider": s["provider"], "model": s["model"], "daily_limit": cfg.ai_daily_limit} if s else None}

    # ---------- accounts ----------
    @app.post("/api/auth/signup")
    def signup(body: SignupIn, request: Request, db: Session = Depends(get_db)):
        limit(request, "auth")
        if not cfg.allow_signup:
            raise HTTPException(403, "Sign-ups are closed.")
        email = body.email.strip().lower()
        if not EMAIL.match(email):
            raise HTTPException(422, "That doesn't look like an email address.")
        user = User(email=email, name=body.name.strip(), pw_hash=hash_password(body.password))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "An account with that email already exists. Sign in instead.")
        return {"token": make_token(user, cfg.secret, cfg.token_days), "user": _user_out(user)}

    @app.post("/api/auth/login")
    def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
        limit(request, "auth")
        user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
        if not user or not verify_password(body.password, user.pw_hash):
            raise HTTPException(401, "Wrong email or password.")
        return {"token": make_token(user, cfg.secret, cfg.token_days), "user": _user_out(user)}

    @app.get("/api/auth/me")
    def me(user: User = Depends(current_user)):
        return _user_out(user)

    @app.post("/api/auth/logout-all")
    def logout_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
        u = db.get(User, user.id)
        u.token_version += 1
        db.commit()
        return {"ok": True}

    @app.delete("/api/auth/me")
    def delete_account(body: DeleteIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "auth", user)
        if not verify_password(body.password, user.pw_hash):
            raise HTTPException(401, "Wrong password.")
        for model in (Progress, ActiveRun, RunSummary, Attempt, Reveal, Question, AIUsage):
            db.execute(delete(model).where(model.user_id == user.id))
        db.execute(delete(User).where(User.id == user.id))
        db.commit()
        return {"ok": True}

    # ---------- progress sync ----------
    @app.get("/api/progress")
    def get_progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
        p, r = db.get(Progress, user.id), db.get(ActiveRun, user.id)
        hist = db.scalars(select(RunSummary).where(RunSummary.user_id == user.id).order_by(RunSummary.created_at.desc()).limit(100)).all()
        return {"progress": p.data if p else None, "run": r.data if r else None, "history": [h.data for h in hist]}

    @app.put("/api/progress")
    def put_progress(body: DataIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "write", user)
        _size_ok(body.data)
        p = db.get(Progress, user.id) or Progress(user_id=user.id)
        p.data, p.updated_at = body.data or {}, utcnow()
        db.merge(p)
        db.commit()
        return {"ok": True}

    @app.put("/api/run")
    def put_run(body: DataIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "write", user)
        _size_ok(body.data)
        db.merge(ActiveRun(user_id=user.id, data=body.data, updated_at=utcnow()))
        db.commit()
        return {"ok": True}

    @app.post("/api/runs")
    def post_run(body: RunIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "write", user)
        _size_ok(body.data)
        rid = f"{user.id}:{body.id}"
        row = db.get(RunSummary, rid)
        if row and row.user_id != user.id:
            raise HTTPException(409, "conflict")
        db.merge(RunSummary(id=rid, user_id=user.id, data=body.data))
        db.commit()
        return {"ok": True}

    # ---------- incidents + grading ----------
    @app.get("/api/incidents")
    def incidents():
        store = app.state.incidents
        return JSONResponse({"incidents": store.public(), "harness": store.harness}, headers={"cache-control": "public, max-age=300"})

    @app.get("/api/incidents/{iid}/solution")
    def solution(iid: str, reason: str = "reveal", user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
        """The reference fix. The coach needs it from step 4 on; asking for it is recorded, and a full
        reveal before a ship marks that ship as practice."""
        inc = app.state.incidents.get(iid)
        if not inc:
            raise HTTPException(404, "No such incident.")
        if user:
            db.add(Reveal(user_id=user.id, incident_id=iid, kind="hint" if reason == "hint" else "reveal"))
            db.commit()
        return {"solution": inc.get("solution") or {}}

    @app.post("/api/grade")
    async def grade(body: GradeIn, request: Request, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
        limit(request, "grade", user)
        inc = app.state.incidents.get(body.incident_id)
        if not inc:
            raise HTTPException(404, "No such incident.")
        try:
            res = await app.state.grader.grade(inc, body.files)
        except GradeError as e:
            raise HTTPException(422, str(e))
        res["practice"] = False
        if user:
            revealed = db.scalar(select(Reveal.id).where(Reveal.user_id == user.id, Reveal.incident_id == body.incident_id, Reveal.kind == "reveal").limit(1))
            res["practice"] = revealed is not None
            a = Attempt(user_id=user.id, incident_id=body.incident_id, base_id=app.state.incidents.base_id(body.incident_id),
                        visible_pass=res["visible"][0], visible_total=res["visible"][1], hidden_pass=res["hidden"][0],
                        hidden_total=res["hidden"][1], tests_frac=res["tests_frac"], intact=res["intact"], flags=res["flags"],
                        practice=res["practice"])
            db.add(a)
            db.commit()
            res["attempt_id"] = a.id
        res["solution"] = inc.get("solution") or {}      # shipped: the reference fix may now be shown
        return res

    @app.get("/api/attempts")
    def attempts(user: User = Depends(current_user), db: Session = Depends(get_db)):
        rows = db.scalars(select(Attempt).where(Attempt.user_id == user.id).order_by(Attempt.created_at.desc()).limit(200)).all()
        return [{"id": a.id, "incident_id": a.incident_id, "base_id": a.base_id, "visible": [a.visible_pass, a.visible_total],
                 "hidden": [a.hidden_pass, a.hidden_total], "tests_frac": a.tests_frac, "intact": a.intact, "flags": a.flags,
                 "practice": a.practice, "at": a.created_at.isoformat()} for a in rows]

    # ---------- AI with the server's key ----------
    def charge(user: User, db: Session, n: int = 1):
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        row = db.scalar(select(AIUsage).where(AIUsage.user_id == user.id, AIUsage.day == day))
        if not row:
            row = AIUsage(user_id=user.id, day=day, count=0)
            db.add(row)
        if row.count + n > cfg.ai_daily_limit:
            raise HTTPException(429, f"You've used today's {cfg.ai_daily_limit} AI calls on the server's key. Add your own key in Settings, or try tomorrow.")
        row.count += n
        db.commit()
        return cfg.ai_daily_limit - row.count

    @app.post("/api/ai/complete")
    async def ai_complete(body: AIIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "ai", user)
        s = server_ai()
        if not s:
            raise HTTPException(503, "This server has no AI key. Add your own key in Settings.")
        remaining = charge(user, db)
        try:
            text = await ai_mod.complete(s["provider"], s["key"], s["model"], body.prompt, body.effort, app.state.ai_client)
        except ai_mod.AIError as e:
            raise HTTPException(e.status, str(e))
        return {"text": text, "remaining": remaining}

    # ---------- generated questions ----------
    def _cat_label(cat: str) -> str:
        if cat not in app.state.cats:
            raise HTTPException(422, "Unknown question category.")
        return app.state.cats[cat]

    @app.get("/api/questions")
    def my_questions(user: User = Depends(current_user), db: Session = Depends(get_db)):
        rows = db.scalars(select(Question).where(Question.user_id == user.id).order_by(Question.created_at)).all()
        return [r.data for r in rows]

    def _store(db: Session, user: User, items: list[dict]):
        for q in items:
            db.add(Question(id=q["id"], user_id=user.id, cat=q["cat"], lvl=q["lvl"], data=q))
        db.commit()

    @app.post("/api/questions")
    def save_questions(body: SaveQuestionsIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        """Save questions the browser generated with the user's own key (validated the same way)."""
        limit(request, "write", user)
        out = []
        for raw in body.questions:
            cat, lvl = raw.get("cat"), raw.get("lvl")
            if cat not in app.state.cats or lvl not in (1, 2, 3):
                continue
            q = validate(raw, cat, lvl)
            if q:
                out.append(q)
        _store(db, user, out)
        return out

    @app.post("/api/questions/generate")
    async def generate(body: GenerateIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
        limit(request, "generate", user)
        label = _cat_label(body.cat)
        s = server_ai()
        if not s:
            raise HTTPException(503, "This server has no AI key. Add your own key in Settings.")
        charge(user, db)
        tag = "topic_" + secrets.token_hex(3)
        prompt = generation_prompt(label, body.lvl, body.count, body.topic, body.avoid, tag)
        try:
            text = await ai_mod.complete(s["provider"], s["key"], s["model"], prompt, "medium", app.state.ai_client)
            data = ai_mod.extract_json(text)
        except ai_mod.AIError as e:
            raise HTTPException(e.status, str(e))
        out = [q for q in (validate(x, body.cat, body.lvl) for x in (data.get("questions") or [])[:body.count]) if q]
        if not out:
            raise HTTPException(502, "The model's questions didn't pass validation. Try again.")
        _store(db, user, out)
        return out

    @app.delete("/api/questions/{qid}")
    def delete_question(qid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
        db.execute(delete(Question).where(Question.id == qid, Question.user_id == user.id))
        db.commit()
        return {"ok": True}

    # ---------- the frontend (same origin, so no CORS needed) ----------
    front = cfg.frontend_dir.resolve()

    @app.get("/config.js")
    def config_js():
        return Response('window.BP_CONFIG = { apiBase: "" , server: true };\n', media_type="text/javascript",
                        headers={"cache-control": "no-store"})

    @app.get("/{path:path}")
    def static(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        if path in ("", "/"):
            path = "index.html"
        if path == "incidents.js":          # holds hidden tests: the server build never serves it
            raise HTTPException(404, "Not found")
        target = (front / path).resolve()
        if front not in target.parents or not target.is_file():
            raise HTTPException(404, "Not found")
        return FileResponse(target, headers={"cache-control": "no-cache"})

    return app


app = create_app()
