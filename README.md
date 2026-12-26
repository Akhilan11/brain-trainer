# Breakpoint interview gym

Practice app for incident-style AI engineering hiring loops (the repo round is a 25-file, ~1,900-line service with five tickets): a timed incident simulation (Read, Patch, Ship),
a production repo round, and an AI-run team call, plus drills, a 116-question bank, flashcards and a readiness score.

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

## Tests (in test/: npm install pyodide@0.26.4 jsdom@24.1.3 codemirror@5.65.16)
- python3 tools/verify.py
- node test/pyo.mjs — all fixes, alts and cheats in real Pyodide
- node test/canary.mjs — the judge's canaries
- node test/lint_solutions.mjs — no lint false positives on fixes and alts
- node test/e2e.mjs ai | none | "ai cm" — jsdom end-to-end with real Pyodide and a stubbed AI
