# Breakpoint interview gym

Practice app for incident-style AI engineering hiring loops (the repo round is a 25-file, ~1,900-line service with five tickets): a timed incident simulation (Read, Patch, Ship),
a production repo round, and an AI-run team call, plus drills, a 116-question bank, flashcards and a readiness score.

## Two ways to run it

**Static (no server).** Serve the `frontend/` folder and open it:

```
git clone https://github.com/Akhilan11/brain-trainer.git
cd brain-trainer/frontend
python3 -m http.server 8000
```

Then open http://localhost:8000. Incidents and grading run in your browser, and progress stays in the browser.

**With the Breakpoint server (v2).** Adds accounts, sync across devices and server-side grading, so hidden tests never reach the browser. Needs Python 3.11 or newer:

```
cd brain-trainer/backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Then open http://localhost:8000. The server serves the app too. It uses a local SQLite file unless `DATABASE_URL` points at Postgres. Set `BP_SECRET` so sign-ins survive restarts. API docs are at http://localhost:8000/api/docs.

Either way you need an internet connection: the page loads CodeMirror from cdnjs and Pyodide 0.26.4 (Python in the browser) from cdn.jsdelivr.net. Pyodide is downloaded the first time you run code.

## AI

The AI parts (the interviewer on the team call, the incident reviewer, the Coach's "Check my thinking" and explanations, flashcard grading, question generation) work in any of these ways:

- **Inside claude.ai** (published as an artifact): the built-in Claude, as before, with progress synced to the artifact's storage.
- **Your own key**: open **Settings**, paste an Anthropic (Claude) or OpenAI key, pick a model and press **Test the key**. The key is stored only in your browser and sent only to Anthropic or OpenAI. Usage is billed to your API account, so use a key with a spending limit.
- **The server's key**: when the server has `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` set, signed-in users can use it, capped by `BP_AI_DAILY_LIMIT` calls a day each.

With none of these the app runs without AI: written answers are scored by keyword (capped at 6/10, marked "Estimate without AI"), you rate yourself against model answers on the call, and the Coach gives nudges but not feedback.

**Generate new questions** in the question bank writes new questions for a topic and level, with a model answer and follow-ups. With **Fresh questions** on in Settings, each mock interview also starts with new questions in your weakest areas.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design, the API, security notes and deployment.

## Layout
- frontend/ — the app (index.html, style.css, app.js, bank.js, generated incidents.js), plus platform.js (AI adapter, server client, settings) and config.js (static or server mode). Python runs in the browser with Pyodide 0.26.4.
- backend/ — the FastAPI server: accounts, progress sync, server-side grading, AI proxy, question generation (see docs/ARCHITECTURE.md).
- incidents/<id>/ — 22 incidents, each with a second version under variants/<name>/ (src/, fix/, meta.py) that the app serves on replay. src/ (buggy files shown to the candidate), fix/ (reference fix), test_visible.py, test_hidden.py,
  alt/ (other correct fixes that must pass), cheat/ (known ways to game the checks that must be caught).
- tools/meta.py — incident stories, logs, traces, hints, root cause, talking points, which files the candidate owns.
- tools/harness.py — the test runner (same code in CPython and Pyodide), sealed in a closure, with a runtime fingerprint of platform modules and the standard library.
- tools/build_incidents.py — regenerates frontend/incidents.js (also computes baseline tests and the "probe" names the tests use to observe each system).
- tools/verify.py — buggy fails, fix and alts pass, every cheat is caught (by tests, the runtime check, or the app's lint).

## Anti-gaming layers (grading a ship)
1. A fresh Python runtime per ship (nothing from the scratch console survives).
2. Tests are renamed to random names and two canary tests are added; if they come back wrong, the ship is flagged.
3. A runtime fingerprint of platform functions, classes and stdlib callables.
4. A lint on the patch (comments and strings ignored, only new patterns): frame access, computed attribute names, code from strings, platform monkeypatching, and touching the data the tests read.
5. Hidden tests built against known wrong fixes (see cheat/).


## Running the checks

Python checks (plain Python 3, no installs), from the repo root:

```
python3 tools/verify.py
```

It runs every incident's buggy code, reference fix, other correct fixes and known cheats, and ends with ALL OK or PROBLEMS. Pass incident folders to check just those, for example `python3 tools/verify.py incidents/slow-query`.

Node checks (Node 18 or newer). Run them from inside `test/`, because the scripts read `../frontend/` and `node_modules/` relative to the current folder:

```
cd test
npm ci
node pyo.mjs              # every fix, alt and cheat in real Pyodide
node canary.mjs           # the grader's canary tests
node lint_solutions.mjs   # the patch lint has no false alarms on fixes and alts
node e2e.mjs none         # end-to-end in jsdom without AI
node e2e.mjs ai           # end-to-end with a stubbed AI
node e2e.mjs ai cm        # the same, with the CodeMirror editor loaded
node lint_parity.mjs      # the server's lint flags exactly what the browser's does
BP_PYTHON=../backend/.venv/bin/python node e2e_v2.mjs   # Settings, keys, generation, then a real server
```

Backend checks (from `backend/`, with `requirements-dev.txt` installed): `python -m pytest -q`. They cover accounts, sync, limits, the AI request shapes, question generation, and every incident through the server grader. Set `BP_TEST_DATABASE_URL` to a Postgres URL to run them against Postgres.

## Regenerating frontend/incidents.js

`frontend/incidents.js` is generated from `incidents/` and `tools/meta.py`. After changing an incident, rebuild it from the repo root:

```
python3 tools/build_incidents.py
```

It rebuilds every incident and its second version, and writes the same file byte for byte when nothing has changed.
