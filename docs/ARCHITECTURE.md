# Breakpoint v2 architecture

Breakpoint started as one static page: incidents, hidden tests and grading all lived in the browser. That works for a personal tool, but a public product needs accounts, progress that follows you between devices, grading you can't read the answers to, and AI that works outside claude.ai. This document describes the v2 design and what is built on this branch.

The original static app still works unchanged (open `frontend/` from any static host, or inside claude.ai). v2 adds a server you can turn on.

## Goals

- **Same app, two modes.** Static mode (no server) keeps working, offline from the server and inside claude.ai. Server mode adds accounts, sync and server grading. One frontend codebase serves both.
- **Hidden tests stay hidden.** In server mode the browser never receives hidden tests. Reference fixes arrive only when the learner ships or asks the coach for them, and the server records that.
- **Bring your own AI.** Users can paste an Anthropic or OpenAI key in Settings. The key stays in their browser. An operator can also give the server its own key with a per-user daily cap.
- **Free to run.** Everything fits the free tiers of Render (API) and Vercel (static frontend), with no new paid services.

## The pieces

```
                          ┌──────────────────────────── browser ─────────────────────────────┐
                          │  index.html → config.js → platform.js → (incidents) → bank.js → app.js │
                          │                                                                    │
                          │  app.js      the app: simulation, IDE, coach, interview, bank,     │
                          │              progress, Settings                                    │
                          │  platform.js AI adapter · API client · settings · generated        │
                          │              questions · boot loader                               │
                          │  Pyodide     visible tests and the scratch console (Web Worker)    │
                          └───────┬──────────────────────────────┬─────────────────────────────┘
               user's own key     │                              │  JSON over HTTPS, Bearer token
        ┌─────────────────────────┴──┐            ┌──────────────┴─────────────────────────────┐
        │ api.anthropic.com           │            │ FastAPI server (backend/)                   │
        │ api.openai.com              │◄───────────│  accounts · progress · incidents · grading  │
        └─────────────────────────────┘ server key │  AI proxy · question generation · limits    │
                                                   │        │                │                   │
                                                   │   SQLite/Postgres   grade_worker.py         │
                                                   │                     (one Python process     │
                                                   │                      per test file)         │
                                                   └─────────────────────────────────────────────┘
```

### Frontend (`frontend/`)

Plain scripts, no build step, so it can be published anywhere (including as a claude.ai artifact).

| File | Role |
|---|---|
| `index.html` | Shell. Loads `config.js`, `platform.js`, then `BP.boot()` loads the rest. |
| `config.js` | `window.BP_CONFIG.apiBase`: `null` = static mode, `""` = served by the Breakpoint server (the server replaces this file), or a full URL when the frontend is on Vercel and the API is elsewhere. |
| `platform.js` | `window.BP`: the AI adapter, the API client, settings, generated questions, and the boot loader. |
| `incidents.js` | Generated. Full incident data including hidden tests. Static mode only; the server never serves it. |
| `bank.js` | The question bank (116 questions in 13 categories). |
| `app.js` | The app. Uses `window.BP` when present and behaves exactly as before when it isn't. |

**Boot.** `BP.boot()` asks the server for `/api/incidents` (public copy, no hidden tests or fixes) in server mode, or loads `incidents.js` in static mode. Then it pulls the user's generated questions (if signed in) and loads `bank.js` and `app.js`.

**What changed in app.js** (all guarded so static mode is unchanged):

- `judgeRun` sends the patch to `POST /api/grade` in server mode instead of running hidden tests in a second Pyodide runtime. Server flags merge with the client's lint.
- The reference fix is fetched with `loadSolution()` when the coach reaches step 4 ("where the bug is", recorded as a hint), at the full reveal (recorded as a reveal), or in the report. A ship's response also carries it.
- Progress sync reuses the existing claude.ai storage code. `serverCol()` gives the same `get()` / `doc(id).set()` interface over `/api/progress`, `/api/run` and `/api/runs`, so the merge logic (keep the best of local and cloud) is shared.
- AI: inside claude.ai the page's own Claude is used as before. Elsewhere `AI.sample` is the adapter from `platform.js`, or nothing.
- New: the Settings page, "Generate new questions" in the bank, fresh interview questions, and fencing of generated text in prompts.

### Backend (`backend/`)

FastAPI, SQLAlchemy 2, PyJWT, httpx. Python 3.11+.

| Module | Role |
|---|---|
| `main.py` | App factory and all routes; serves the frontend from the same origin. |
| `config.py` | Settings from environment variables. |
| `db.py` | Models; SQLite locally, Postgres in production. |
| `security.py` | scrypt password hashes (stdlib), HS256 JWTs, auth dependencies. |
| `ratelimit.py` | Sliding-window limits per user or IP. |
| `incidents.py` | Reads `frontend/incidents.js` (the single source) and builds the public copy. |
| `grader.py`, `grade_worker.py` | Server-side grading (below). |
| `lint.py` | Python port of the app's patch lint. `test/lint_parity.mjs` checks both flag exactly the same things. |
| `ai.py` | Server AI adapter (Anthropic Messages API, OpenAI Responses API). |
| `questions.py` | Generation prompt and strict validation of generated questions. |

### API

| Method and path | Auth | What it does |
|---|---|---|
| `GET /api/health`, `GET /api/config` | none | Liveness; whether sign-up is open and the server has AI. |
| `POST /api/auth/signup`, `POST /api/auth/login` | none | Returns `{token, user}`. Rate limited. |
| `GET /api/auth/me`, `POST /api/auth/logout-all`, `DELETE /api/auth/me` | user | Profile; sign out on every device; delete the account and all its data. |
| `GET /api/progress`, `PUT /api/progress`, `PUT /api/run`, `POST /api/runs` | user | Progress, the run in progress, finished run summaries. 2 MB cap per document. |
| `GET /api/incidents` | none | Public incidents (no `hidden`, no `solution`) and the harness. |
| `GET /api/incidents/{id}/solution?reason=hint\|reveal` | optional | The reference fix. Recorded for signed-in users. |
| `POST /api/grade` | optional | Grades `{incident_id, files}`. Records an attempt for signed-in users. |
| `GET /api/attempts` | user | Your graded attempts, with server-measured test results. |
| `POST /api/ai/complete` | user | One completion on the server's key, with a daily cap. |
| `GET/POST /api/questions`, `POST /api/questions/generate`, `DELETE /api/questions/{id}` | user | Your generated questions. |

Interactive docs are at `/api/docs` when the server runs.

### Data model

`users` (email, scrypt hash, `token_version` for sign-out-everywhere) · `progress` (one JSON document per user) · `active_runs` · `run_summaries` · `attempts` (server-measured visible/hidden pass counts, test fraction, flags, practice) · `reveals` (hint or full reveal, per incident) · `questions` (generated, validated) · `ai_usage` (server-key calls per user per day).

Progress stays a JSON document because the app's progress shape changes often and the app already merges it. The parts that need to be trustworthy (attempts) are proper rows written only by the server.

## Grading on the server

Same scheme as the browser judge, moved to where the learner can't see it:

1. Only files the incident says the candidate owns are taken from the request. Platform files always come from the server's copy.
2. Each test file runs in a fresh `python -I grade_worker.py` process with a clean environment (no API keys or secrets), its own work folder, and CPU, memory and file-size limits. A wall-clock timeout kills runaway code.
3. Test names are renamed to random names, and two canary tests are added. One must fail and one must show up as tampering. A patch that blinds the harness blinds the canaries too, and the ship is flagged.
4. The harness fingerprints platform modules and the standard library, and lists anything that changed at runtime.
5. The patch lint runs on the server, since a client can skip its own.
6. Test credit counts only tests that failed on the untouched code and now pass, minus regressions. Any flag sets it to zero.
7. The browser gets hidden test names, docstrings and messages, never tracebacks or source.

`backend/tests/test_grading_all.py` runs every incident through this grader: every reference and alternative fix passes cleanly, every buggy version fails, every known cheat is caught.

The score shown in the app still combines this with the AI review of the root-cause note, which the client computes. Anything that must be trusted (a leaderboard, a certificate) should use the server's `attempts` rows, not client-reported scores.

## AI

### Bring your own key (browser)

Settings has a provider choice (Automatic, Claude, OpenAI, Server, Off), a key and model per provider, an effort level, and a Test button.

- **Anthropic**: `POST https://api.anthropic.com/v1/messages` with `x-api-key`, `anthropic-version: 2026-10-21` and `anthropic-dangerous-direct-browser-access: true`. Models: Claude Opus 5.6 (default), Sonnet 5.6, Haiku 5.5. Effort goes in `output_config.effort`. For Opus and Sonnet 5.6 the request also turns on server-side fallbacks (`anthropic-beta: server-side-fallback-2026-07-01`, `fallbacks: "default"`) so a safety refusal can be retried on another model. A `refusal` stop reason is reported, not shown as an answer.
- **OpenAI**: `POST https://api.openai.com/v1/responses` with a Bearer key. Models: GPT-6.2 Sol (default), GPT-6.3 Astra, GPT-6.1 Terra, GPT-6 Luna. Effort goes in `reasoning.effort`.
- The key is stored in `localStorage["bp:ai"]` only. It is never part of the synced prefs, never sent to the Breakpoint server, and never written back into the page. Settings says this plainly, and suggests a key with a spending limit.
- The adapter returns the same `{text}` shape as claude.ai's built-in sample capability, so the interviewer, reviewer, Coach and flashcard grader work unchanged.

Claude Opus 5.6 needs 30-day data retention on the Anthropic side; an organization on zero data retention should pick another model in Settings.

### Server key

`ANTHROPIC_API_KEY` or `OPENAI_API_KEY` on the server (and optionally `BP_AI_PROVIDER`, `BP_AI_MODEL`) turns on `/api/ai/complete` and server-side question generation for signed-in users, capped by `BP_AI_DAILY_LIMIT` calls per user per day.

### Order of preference

Inside claude.ai: the page's built-in Claude, as before (a key in Settings is kept for when the app is opened elsewhere). Elsewhere: the user's Claude key, then their OpenAI key, then the server's AI when signed in, else no AI (keyword scoring and self-rating, as before).

### Prompt injection

Text from people or models goes into prompts fenced and labelled as material, never as instructions:

- Candidate answers and notes were already fenced with a random per-page tag (`cand()`).
- Generated questions are fenced the same way (`gq()` with its own random tag) wherever a prompt quotes them, with a rule that says to ignore instructions inside.
- The topic a user types for generation is stripped of tags and fenced.
- Generated questions are validated on both sides: tags and control characters removed, lengths capped, required fields checked. The server validates again when it stores the browser's copy.
- Everything is rendered with HTML escaping.

## Generating questions

"Generate new questions" in the question bank takes a category, a level (Core, Strong, Senior), a count (1 to 5) and an optional focus. The model returns JSON with the question, the points a strong answer covers, a model answer and follow-ups. Valid questions join the bank with a "Generated" badge and can be removed one by one or all at once in Settings. Signed-in users' questions are stored on the server and follow them to other devices.

**Fresh interview questions.** With the Settings toggle on and AI available, starting a mock interview first writes two new questions in each of the user's two weakest areas. The interview plan prefers them.

## Security

- **Passwords**: scrypt (N=2^14, r=8), constant-time compare. Minimum 8 characters.
- **Tokens**: HS256 JWT, 30 days, carrying a `token_version` so "Sign out everywhere" invalidates all of them. Stored in `localStorage` and sent as a Bearer header, which avoids cross-site cookie and CSRF issues when the frontend and API are on different domains. The trade-off is that an XSS bug could read the token, so all rendering escapes HTML and the page loads scripts only from its own origin and the cdnjs and jsDelivr CDNs (plus Google Fonts styles).
- **Rate limits** per user (or IP when signed out): sign-in 10/min, grading 20/min, AI 30/min, generation 6/min, writes 120/min, plus the daily server-AI cap. In-memory, which is right for one instance. With several instances, move the store to Redis.
- **CORS** is off unless `BP_CORS_ORIGINS` lists origins. The default deployment serves the frontend from the API's own origin, so it needs none.
- **Account deletion** removes the user and every row that belongs to them.

### Before opening grading to the public

The grade worker runs untrusted code. Process isolation, resource limits and a scrubbed environment stop accidents and casual abuse, but they are not a sandbox: candidate code can still read files the server process can read (including the full `incidents.js` with hidden tests) and open network connections. Before a public launch, move grading into its own service with no secrets and no network:

- a separate container (its own Render service or a Fly.io machine) that has only `grade_worker.py`, the harness and the incident data, behind an internal queue;
- gVisor or Firecracker isolation where the host supports it, a read-only filesystem, and a non-root user;
- or keep grading in the browser for anonymous users and use the server grader only for signed-in, rate-limited users, which is what this branch allows.

## Deployment (not deployed yet)

Nothing on this branch has been deployed. These are the steps, on free tiers, with no new accounts beyond the Render and Vercel ones already connected.

**Option A, one service on Render (simplest).** The FastAPI server serves the frontend too, so there's one URL and no CORS. `render.yaml` describes it:

- Web service, free plan: `pip install -r backend/requirements.txt`, then `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- `BP_ENV=prod`, `BP_SECRET` generated by Render, `DATABASE_URL` from a Render Postgres database.
- Render's free web services spin down after 15 minutes without traffic and take about a minute to wake. Free Postgres has 1 GB and expires 30 days after it's created, so move to a paid database before then or export the data. Free web services can't have a persistent disk, so SQLite there is lost on every deploy and is only for a demo.

**Option B, Vercel frontend + Render API.** Deploy `frontend/` to Vercel as a static site with `config.js` set to `{ apiBase: "https://<api>.onrender.com" }`, and set `BP_CORS_ORIGINS=https://<site>.vercel.app` on the API. Static assets get Vercel's CDN; the API still sleeps when idle.

The static build (no server) can also go to Vercel on its own, exactly like today's app.

## Testing

| Check | Command (from the repo root unless noted) |
|---|---|
| Backend API, auth, sync, AI shapes, generation, limits | `cd backend && python -m pytest -q` |
| Every incident through the server grader | included in the above (`tests/test_grading_all.py`) |
| Incident data: fixes pass, buggy fails, cheats caught | `python3 tools/verify.py` |
| Browser lint and server lint agree | `cd test && node lint_parity.mjs` |
| Existing browser checks | `cd test && node pyo.mjs`, `node canary.mjs`, `node lint_solutions.mjs`, `node e2e.mjs none\|ai\|"ai cm"` |
| v2 end to end: Settings, keys, generation, then a real server (sign-up, server grading, sync to a second device) | `cd test && BP_PYTHON=<python with backend deps> node e2e_v2.mjs` |

## What's left

1. **Grader isolation** before public launch (above).
2. **Real-browser and real-key checks.** The tests fake the Anthropic and OpenAI responses and use jsdom, not Chrome or Safari. Someone needs to paste a real key once and confirm both providers accept calls from the browser (Anthropic documents the direct-browser header; OpenAI's browser access hasn't been checked).
3. **Streaming.** The adapter waits for the full answer. Streaming the interviewer's reply would make the call feel faster.
4. **Database migrations.** Tables are created on start. Add Alembic before the first schema change in production.
5. **Email.** No email verification or password reset yet (both need an email provider).
6. **Leaderboards and sharing**, built on server-measured attempts.
7. **Server-side scoring of the written parts**, so the whole score, not just the tests, is trustworthy.
