"""One AI adapter for the server: the same request shapes the browser adapter (frontend/platform.js) uses.

Anthropic: POST /v1/messages (raw HTTP so the backend needs no SDK); OpenAI: POST /v1/responses.
Model output is data: callers parse it as JSON and validate every field before it is stored or shown."""
import json
import re

import httpx

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
OPENAI_URL = "https://api.openai.com/v1/responses"
ANTHROPIC_VERSION = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"

MODELS = {
    "anthropic": ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"],
    "openai": ["gpt-6.2-sol", "gpt-6.3-astra", "gpt-6.1-terra", "gpt-6-luna"],
}
DEFAULT_MODEL = {"anthropic": "claude-opus-5-6", "openai": "gpt-6.2-sol"}
EFFORTS = ("low", "medium", "high")


class AIError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def _supports_fallbacks(model: str) -> bool:
    return bool(re.match(r"claude-(opus|sonnet)-5-[56]$", model))


def anthropic_request(model: str, prompt: str, effort: str, max_tokens: int = 16000):
    body = {"model": model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}],
            "output_config": {"effort": effort}}
    headers = {"anthropic-version": ANTHROPIC_VERSION, "content-type": "application/json"}
    if _supports_fallbacks(model):
        body["fallbacks"] = "default"
        headers["anthropic-beta"] = FALLBACK_BETA
    return body, headers


def anthropic_text(data: dict) -> str:
    if data.get("stop_reason") == "refusal":
        raise AIError("The model declined this request.", 422)
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    if not text.strip():
        raise AIError("The model returned no text.")
    return text


def openai_request(model: str, prompt: str, effort: str, max_tokens: int = 16000):
    return {"model": model, "input": prompt, "reasoning": {"effort": effort}, "max_output_tokens": max_tokens}


def openai_text(data: dict) -> str:
    parts = []
    for item in data.get("output") or []:
        if item.get("type") == "message":
            for c in item.get("content") or []:
                if c.get("type") == "output_text":
                    parts.append(c.get("text", ""))
                elif c.get("type") == "refusal":
                    raise AIError("The model declined this request.", 422)
    text = "".join(parts) or data.get("output_text") or ""
    if not text.strip():
        raise AIError("The model returned no text.")
    return text


def _err_message(r: httpx.Response) -> str:
    try:
        e = r.json().get("error") or {}
        msg = e.get("message") if isinstance(e, dict) else str(e)
    except Exception:
        msg = r.text[:200]
    return f"AI provider error {r.status_code}: {msg}"[:400]


async def complete(provider: str, key: str, model: str, prompt: str, effort: str = "medium",
                   client: httpx.AsyncClient | None = None) -> str:
    if provider not in MODELS:
        raise AIError("Unknown AI provider.", 400)
    effort = effort if effort in EFFORTS else "medium"
    own = client is None
    client = client or httpx.AsyncClient(timeout=httpx.Timeout(180, connect=15))
    try:
        if provider == "anthropic":
            body, headers = anthropic_request(model, prompt, effort)
            r = await client.post(ANTHROPIC_URL, json=body, headers={**headers, "x-api-key": key})
            if r.status_code >= 400:
                raise AIError(_err_message(r), r.status_code if r.status_code in (401, 429) else 502)
            return anthropic_text(r.json())
        r = await client.post(OPENAI_URL, json=openai_request(model, prompt, effort),
                              headers={"authorization": f"Bearer {key}", "content-type": "application/json"})
        if r.status_code >= 400:
            raise AIError(_err_message(r), r.status_code if r.status_code in (401, 429) else 502)
        return openai_text(r.json())
    except httpx.HTTPError as e:
        raise AIError(f"Couldn't reach the AI provider ({type(e).__name__}).")
    finally:
        if own:
            await client.aclose()


def extract_json(text: str):
    m = re.search(r"\{[\s\S]*\}", text or "")
    if not m:
        raise AIError("The model didn't return JSON.")
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        raise AIError("The model returned malformed JSON.")
