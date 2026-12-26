# Breakpoint interview gym

Practice app for incident-style AI engineering hiring loops (the repo round is a 25-file, ~1,900-line service with five tickets): a timed incident simulation (Read, Patch, Ship),
a production repo round, and an AI-run team call, plus drills, a 116-question bank, flashcards and a readiness score.

## Quick start

The app is a static site. Serve the `site/` folder and open it in a browser:

```
git clone https://github.com/Akhilan11/brain-trainer.git
cd brain-trainer/site
python3 -m http.server 8000
```

Then open http://localhost:8000. Any static file server works.

You need an internet connection: the page loads CodeMirror from cdnjs and Pyodide 0.26.4 (Python in the browser) from cdn.jsdelivr.net. Pyodide is downloaded the first time you run code, so the first run takes a little longer.

## What works where

The AI parts (the interviewer on the team call, the incident reviewer, the Coach's "Check my thinking" and line-by-line explanations, flashcard grading, Claude dictation and voice) use the capabilities a claude.ai artifact page provides (`window.claude`). There is no setting for an API key.

- **Inside claude.ai** (published as an artifact): everything works, and progress also syncs to the artifact's storage for your account.
- **Anywhere else** (localhost or your own hosting): the app runs without AI.
  - Incidents, the repo round, tests and the patch checks run fully in your browser.
  - Written answers on an incident are scored by keyword and capped at 6/10, marked "Estimate without AI".
  - On the team call you compare your answer to the model answer and rate yourself.
  - The Coach still gives nudges, but "Check my thinking" is hidden.
  - Voice input falls back to your browser's speech recognition where it has one.
  - Progress is saved in the browser's localStorage only.

## Layout
- site/ — the static app (index.html, style.css, app.js, bank.js, generated incidents.js). Python runs in the browser with Pyodide 0.26.4.
- incidents/<id>/ — 22 incidents, each with a second version under variants/<name>/ (src/, fix/, meta.py) that the app serves on replay. src/ (buggy files shown to the candidate), fix/ (reference fix), test_visible.py, test_hidden.py,
  alt/ (other correct fixes that must pass), cheat/ (known ways to game the checks that must be caught).
- tools/meta.py — incident stories, logs, traces, hints, root cause, talking points, which files the candidate owns.
- tools/harness.py — the test runner (same code in CPython and Pyodide), sealed in a closure, with a runtime fingerprint of platform modules and the standard library.
- tools/build_incidents.py — regenerates site/incidents.js (also computes baseline tests and the "probe" names the tests use to observe each system).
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

Node checks (Node 18 or newer). Run them from inside `test/`, because the scripts read `../site/` and `node_modules/` relative to the current folder:

```
cd test
npm ci
node pyo.mjs              # every fix, alt and cheat in real Pyodide
node canary.mjs           # the grader's canary tests
node lint_solutions.mjs   # the patch lint has no false alarms on fixes and alts
node e2e.mjs none         # end-to-end in jsdom without AI
node e2e.mjs ai           # end-to-end with a stubbed AI
node e2e.mjs ai cm        # the same, with the CodeMirror editor loaded
```

## Regenerating site/incidents.js

`site/incidents.js` is generated from `incidents/` and `tools/meta.py`. After changing an incident, rebuild it from the repo root:

```
python3 tools/build_incidents.py
```

Known issue: right now this stops with "fix touches files the candidate can't edit" on repo-learnbot. `incidents/repo-learnbot/fix/` still holds `cache.py` and `chunker.py`, and `alt/scope-in-get_or_compute/` is a whole older fix; both are from an older version of the repo round that the app no longer uses. For the same reason `verify.py` currently ends with PROBLEMS on that alt. The committed `site/incidents.js` is fine and the app runs as is.
