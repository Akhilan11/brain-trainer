p = '/home/user/bp/site/app.js'
c = open(p).read()


def rep(a, b, n=1):
    global c
    assert c.count(a) == n, (a[:100], c.count(a))
    c = c.replace(a, b)


# 1. Coach "check my thinking": only what the learner has unlocked goes into the prompt
rep('''    const later = COACH_STEPS.slice(COACH_STEPS.findIndex(s => s.k === k) + 1).map(s => s.t).join(", ");
    const prompt = `You are a patient senior engineer coaching a learner through debugging a production incident. Teach the thinking, not the answer.
CURRENT STEP: ${COACH_STEPS.find(s => s.k === k).t}. LATER STEPS (do not do these yet): ${later || "none"}.
INCIDENT (for you only): ${inc.title}. ${inc.summary}
LOGS: ${inc.logs.join(" | ")}
TRUE ROOT CAUSE (secret unless the current step is "Explain why it breaks" or later): ${inc.root}
REFERENCE FIX (secret unless the current step is "Design and verify the fix"): ${inc.fix}''', '''    const si = COACH_STEPS.findIndex(s => s.k === k);
    const later = COACH_STEPS.slice(si + 1).map(s => s.t).join(", ");
    // Only what the learner has already unlocked goes into the prompt, so no answer can coax out a later step.
    const known = [`INCIDENT: ${inc.title}. ${inc.summary}`, `METRICS: ${inc.metrics.map(m => m.k + " " + m.v).join("; ")}`];
    if (si >= 1) known.push(`SUSPECT LIST SHOWN: ${(AREA_SUSPECTS[inc.area] || []).join("; ")}`);
    if (si >= 2) known.push(`LOGS: ${inc.logs.join(" | ")}`, `TRACE: ${(inc.trace || []).map(t => t[1] + " " + t[2] + "ms " + (t[3] || "")).join(" | ")}`);
    if (si >= 3) known.push(`WHERE THE BUG IS: ${coachChanged(inc).map(x => x.file + ":" + (x.line + 1) + (x.fn ? " " + x.fn + "()" : "")).join(", ")}`, `CODE:\\n${Object.keys(inc.solution || {}).map(f => "### " + f + "\\n" + inc.files[f]).join("\\n").slice(0, 5000)}`);
    if (si >= 4) known.push(`ROOT CAUSE: ${inc.root}`);
    if (si >= 5) known.push(`FIX APPROACH: ${inc.fix}`);
    const prompt = `You are a patient senior engineer coaching a learner through debugging a production incident. Teach the thinking, not the answer.
CURRENT STEP: ${COACH_STEPS[si].t}. LATER STEPS (not unlocked yet): ${later || "none"}.
WHAT THE LEARNER HAS SEEN SO FAR (all you know too):
${known.join("\\n")}''')
rep('''Reply in plain words a junior engineer understands. Say specifically what is right in their thinking, then what's missing or wrong, without revealing anything from a later step.''', '''Reply in plain words a junior engineer understands. Judge their reasoning against the evidence above: say specifically what is sound, then what's missing or doesn't follow. Don't guess at the cause beyond what the evidence shows.''')

# 7. free step's nudge must not be a paid hint
rep('''      nudges: [inc.hints[0], "Read the logs for anything that changed just before the symptom started."] };''', '''      nudges: ["Read the logs for anything that changed just before the symptom started: a deploy, a config value, a data refresh.", "For each suspect, ask: if this were the cause, what else would I expect to see?"] };''')

# 2. Revert must respect read-only (shipped) files
rep('''(modified(id).includes(st.file) ? `<button class="ide-revert" id="reset">Revert file</button>` : "");
  const rv = $("#reset"); if (rv) rv.onclick = () => confirmModal(`Revert ${st.file}?`, "Your changes to this file will be lost.", "Revert", () => { st.files[st.file] = inc.files[st.file];''', '''(modified(id).includes(st.file) && !ideRO(inc, st, st.file) ? `<button class="ide-revert" id="reset">Revert file</button>` : "");
  const rv = $("#reset"); if (rv) rv.onclick = () => confirmModal(`Revert ${st.file}?`, "Your changes to this file will be lost.", "Revert", () => { if (ideRO(inc, st, st.file)) return; st.files[st.file] = inc.files[st.file];''')

# 3. shortcut double-handling
rep('''  document.addEventListener("keydown", e => {
    if (!$("#ide") || $(".ide-pal-back") || document.querySelector("[role=dialog]:not(.ide-pal)")) return;''', '''  document.addEventListener("keydown", e => {
    if (e.defaultPrevented || !$("#ide") || $(".ide-pal-back") || document.querySelector("[role=dialog]:not(.ide-pal)")) return;''')
rep('''          "Ctrl-G": "jumpToLine", "Cmd-G": "jumpToLine",''', '''          "Ctrl-G": "jumpToLine", "Cmd-G": "jumpToLine", "Shift-Ctrl-F": () => ideSearchSel(), "Shift-Cmd-F": () => ideSearchSel(),
          "Ctrl-P": () => idePalette(""), "Cmd-P": () => idePalette(""), "Shift-Ctrl-O": () => idePalette("@"), "Shift-Cmd-O": () => idePalette("@"),''')
rep('''    else if (mod && e.shiftKey && k === "f") { e.preventDefault(); const c = ideCtx(); if (c) { const w = cm && cm.getSelection(); if (w && !w.includes("\\n")) c.st.sq = w; c.st.side = "explorer"; } ideAct("search"); }''', '''    else if (mod && e.shiftKey && k === "f") { e.preventDefault(); ideSearchSel(); }''')
rep('''let ideKeysBound = false;''', '''function ideSearchSel() { const c = ideCtx(); if (!c) return; const w = cm && cm.getSelection(); if (w && !w.includes("\\n")) c.st.sq = w; c.st.side = "explorer"; ideAct("search"); }
let ideKeysBound = false;''')

# palette tab trap
rep('''    else if (e.key === "Escape") { e.preventDefault(); close(); }
  };''', '''    else if (e.key === "Escape") { e.preventDefault(); close(); }
    else if (e.key === "Tab") { e.preventDefault(); sel = (sel + (e.shiftKey ? items.length - 1 : 1)) % Math.max(1, items.length); draw(); }
  };''')

# 4. coaching after ship doesn't count
rep('''  const coachStep = st.coachMax ?? -1, coachPts''', '''  st.coachAtShip = st.coachMax ?? -1;
  const coachStep = st.coachAtShip, coachPts''')
rep('''HINTS USED: ${st.hints}. COACH: ${(st.coachMax ?? -1) < 0 ? "not used" : "used through step " + ((st.coachMax ?? 0) + 1) + " of 7 (" + COACH_STEPS[st.coachMax].t + ")"}.''', '''HINTS USED: ${st.hints}. COACH: ${(st.coachMax ?? -1) < 0 ? "not used" : "used through step " + ((st.coachMax ?? 0) + 1) + " of 7 (" + COACH_STEPS[st.coachMax].t + ")"}${(st.coachMax ?? -1) >= 4 ? " (they were shown the root cause, so judge the root-cause note as recall, not discovery)" : ""}.''')
rep('''if (run.mode === "drill") recordIncident(id, st.score, !review, (st.coachMax ?? -1) >= 3);''', '''if (run.mode === "drill") recordIncident(id, st.score, !review, (st.coachAtShip ?? -1) >= 3);''')
rep('''items.forEach(it => recordIncident(it.id, it.score, run.inc[it.id]?.review?.heuristic, (run.inc[it.id]?.coachMax ?? -1) >= 3));''', '''items.forEach(it => recordIncident(it.id, it.score, run.inc[it.id]?.review?.heuristic, (run.inc[it.id]?.coachAtShip ?? run.inc[it.id]?.coachMax ?? -1) >= 3));''')
rep('''${(st.coachMax ?? -1) >= 0 ? `<span class="pill lilac">Coach: ${st.coachMax + 1} of 7 steps</span>` : ""}''', '''${(st.coachAtShip ?? -1) >= 0 ? `<span class="pill lilac">Coach: ${st.coachAtShip + 1} of 7 steps</span>` : ""}''')

# 13. root cause shown by the coach can't be scored as discovered
rep('''  if (keywordScore(st.note, inc.root, 10) === 0) rc = Math.min(rc, 4);''', '''  if (keywordScore(st.note, inc.root, 10) === 0) rc = Math.min(rc, 4);
  if (run.mode !== "drill" && (st.coachMax ?? -1) >= 4) rc = Math.min(rc, 5);                 // the coach showed the root cause''')

# 8. terminal: Python understands ';' itself
rep('''const code = inp.value.replace(/;\\s*/g, "\\n");''', '''const code = inp.value;''')

# 9. go to definition: no wild jumps for library calls
rep('''    if (f) { const s = top(f, word); if (s) return s; }
    const methods = syms.filter(s => s.name === word && s.parent);   // obj.method(): any class's method of that name
    if (methods.length) return methods.find(s => s.file === curFile) || methods.find(s => isOwned(inc, s.file)) || methods[0];''', '''    if (f) { const s = top(f, word); if (s) return s; }
    if (q && !f) return null;                                          // a library module (json, asyncio…): not in this service
    if (qual === "self" || syms.some(s => s.name === qual)) {          // obj.method() where obj is something this service defines
      const methods = syms.filter(s => s.name === word && s.parent);
      if (methods.length) return methods.find(s => s.file === curFile) || methods.find(s => isOwned(inc, s.file)) || methods[0];
    }
    return null;''')

# 11. coached solves don't raise the best score; 12. legacy progress and merged 'seen'
rep('''  p.best = Math.max(p.best || 0, score); p.attempts = (p.attempts || 0) + 1; p.last = score; p.at = now();
  S.prog.inc[id] = p; bumpArea(byId[id].area, score, w);''', '''  if (!coached) p.best = Math.max(p.best || 0, score); else p.coachedBest = Math.max(p.coachedBest || 0, score);
  p.attempts = (p.attempts || 0) + 1; p.last = score; p.at = now();
  S.prog.inc[id] = p; bumpArea(byId[id].area, score, w);''')
rep('''  const p = S.prog.inc[b.id] || {}, seen = p.seen || [];''', '''  const p = S.prog.inc[b.id] || {}, seen = p.seen || (p.attempts ? [b.id] : []);   // progress saved before versions existed''')
open(p, 'w').write(c)
print("app ok")

p2 = '/home/user/bp/tools/variants.py'
v = open(p2).read()
s = v.index('  "slow-query": {"key-order": dict(')
e = v.index('  "agent-loop":')
v = v[:s] + '''  "slow-query": {"key-order": dict(
    summary="PERF-212 added an index for the learner dashboard last sprint, but power learners still see it time out, Mongo logs 'Sort exceeded memory limit' for them, and CPU at peak is 85%. Every recent_activity() call sorts in memory.",
    metrics=[("Dashboard errors", "3.1%", "all power learners"), ("In-memory sorts", "100%", "of calls"), ("Biggest learner history", "180k events", "in one course"), ("Mongo CPU at peak", "85%", "")],
    logs=["db.learner_progress.find({learner_id, course_id}).sort({updated_at:-1}).limit(20)", "winningPlan: IXSCAN learner_id_1_course_id_1 -> SORT (in memory, blocking)", "OperationFailed: Sort exceeded memory limit of 104857600 bytes (learner L-77, course C-3)", "PERF-212 deployed Tuesday: 'index for the dashboard filter'", "mongod  cache hit ratio 99%"],
    trace=[(0, "GET /v1/dashboard", 2400, "status=500 for L-77"), (1, "mongo find learner_progress", 2350, "IXSCAN, then in-memory SORT of 180k docs"), (1, "render", 0, "never ran")],
    hints=["An index is used for the filter. Ask whether it can also hand back the rows already in the requested order.", "The index covers learner_id and course_id but not updated_at, so every call fetches all of that learner's documents for the course and sorts them in memory before applying limit(20). For heavy users that hits the sort memory limit.", "Add updated_at to the index after the equality keys (Equality, Sort, Range): (learner_id, course_id, updated_at desc), and drop the old two-key index."],
    root="The new index matched the filter but not the sort, so MongoDB read every matching document and sorted them in memory before limit(20); for learners with long histories that exceeded the sort memory limit and failed.",
    fix="Replace the index with one in Equality, Sort, Range order, learner_id, course_id, then updated_at descending, so rows come back pre-sorted and limit(20) stops after 20.")},
''' + v[e:]
v = v.replace('"09:12:20 INFO  rag      top cosine 0.06 (was 0.71 yesterday)"', '"09:12:20 INFO  rag      top_k=4 cosine=[0.06, 0.04, 0.02, -0.01]"')
open(p2, 'w').write(v)
print("variants ok")
