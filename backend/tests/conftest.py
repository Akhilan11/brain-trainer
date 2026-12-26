import json
import os
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


class FakeAI:
    """Stands in for the Anthropic and OpenAI APIs and records what was sent."""

    def __init__(self):
        self.calls = []
        self.reply = '{"questions":[{"q":"How would you cap LLM spend per tenant in a FastAPI service?","points":["Count tokens per request","Budget per tenant in Redis","Reject or degrade when over"],"model":"I would meter tokens per tenant on every call, keep a running budget in Redis with a daily window, and when a tenant is over budget I would switch them to a smaller model or reject with a clear error.","follow":["What if the count lags?"]}]}'
        self.status = 200

    def handler(self, request: httpx.Request):
        body = json.loads(request.content)
        self.calls.append({"url": str(request.url), "headers": dict(request.headers), "body": body})
        if self.status != 200:
            return httpx.Response(self.status, json={"error": {"message": "boom"}})
        if "anthropic" in str(request.url):
            return httpx.Response(200, json={"content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": self.reply}], "stop_reason": "end_turn"})
        return httpx.Response(200, json={"status": "completed", "output": [{"type": "reasoning"}, {"type": "message", "content": [{"type": "output_text", "text": self.reply}]}]})


@pytest.fixture
def fake_ai():
    return FakeAI()


def make(tmp_path, fake_ai, **over):
    cfg = Settings()
    cfg.database_url = os.environ.get("BP_TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    if os.environ.get("BP_TEST_DATABASE_URL"):           # a real Postgres: start each test from empty tables
        from sqlalchemy import create_engine
        from app.db import Base
        eng = create_engine(cfg.database_url.replace("postgresql://", "postgresql+psycopg://", 1))
        Base.metadata.drop_all(eng); eng.dispose()
    cfg.secret = "test-secret-" + "x" * 32
    for k, v in over.items():
        setattr(cfg, k, v)
    app = create_app(cfg)
    app.state.ai_client = httpx.AsyncClient(transport=httpx.MockTransport(fake_ai.handler))
    return TestClient(app)


@pytest.fixture
def client(tmp_path, fake_ai):
    return make(tmp_path, fake_ai, anthropic_key="sk-test", openai_key="")


@pytest.fixture
def make_client(tmp_path, fake_ai):
    return lambda **over: make(tmp_path, fake_ai, **over)


def signup(client, email="a@example.com", pw="correct horse"):
    r = client.post("/api/auth/signup", json={"email": email, "password": pw, "name": "A"})
    assert r.status_code == 200, r.text
    return {"authorization": "Bearer " + r.json()["token"]}
