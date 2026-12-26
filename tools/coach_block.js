// ================= Coach: teaches the debugging process, one step at a time =================
// Seven steps, each revealed only when the learner asks: read the symptom, list suspects, find the
// evidence, narrow to the code, explain why, design and verify the fix, and only then the full fix with
// a line-by-line explanation. Each step asks the learner a question; with Claude available, their answer
// gets Socratic feedback (what's right, one guiding question) that never gives away later steps.
// Free in drills. In scored runs each deeper step costs points, and seeing the full fix caps the incident.
const COACH_STEPS = [
  { k: "symptom", t: "Read the symptom", cost: 0 },
  { k: "suspects", t: "List suspects", cost: 0 },
  { k: "evidence", t: "Find the evidence", cost: 5 },
  { k: "narrow", t: "Narrow to the code", cost: 15 },
  { k: "why", t: "Explain why it breaks", cost: 25 },
  { k: "fix", t: "Design and verify the fix", cost: 35 },
  { k: "reveal", t: "See the full fix, explained", cost: 50 },
];
const AREA_SUSPECTS = {
  Agents: ["the loop has no stopping condition or budget", "tool results come back in a shape the model doesn't recognise", "a shared or mis-keyed state store", "tool names, arguments or outputs aren't validated or bounded"],
  RAG: ["the query and the index use different embedding models or settings", "the similarity threshold or top-k is wrong", "chunking or ingestion dropped content", "results aren't filtered or scoped"],
  Backend: ["a request handler assumes an input shape that changed", "a dependency or config value is wrong in production", "errors are swallowed or turned into 500s"],
  "Async backend": ["blocking work runs on the event loop", "resources (clients, tasks, pools) are created per request or never closed", "state is shared between concurrent requests"],
  Database: ["the query can't use an index (scan, in-memory sort)", "the index doesn't match the filter or sort order", "too much data is read for what's returned"],
  Streaming: ["the response is buffered instead of streamed", "a background task or generator isn't cancelled or closed", "timeouts or keep-alives are missing"],
  "LLM reliability": ["the model's output isn't validated against the schema", "there's no retry or repair path, or it retries forever", "the prompt doesn't state the contract"],
  Reliability: ["retries or redeliveries repeat side effects", "timeouts are shorter than the real work", "there's no backoff or idempotency"],
  "LLM apps": ["the context grows without limit", "the wrong content is sent to the model", "limits aren't enforced before the call"],
  Cost: ["the expensive model or call is used where a cheaper path would do", "caching is missing or keyed wrong", "work is repeated"],
  Security: ["untrusted text is treated as instructions", "secrets or other users' data are in the prompt", "outputs aren't checked before use"],
  Quality: ["the measurement itself is wrong (denominator, leakage, judge)", "answers aren't grounded in sources", "a gate passes for the wrong reason"],
  DevOps: ["config parsing or a default changed with the deploy", "a required setting is missing", "health checks or startup fail for an unrelated reason"],
  "Production repo": ["each ticket points to a different module", "the most recent commit touching that module", "a shared helper used by more than one ticket"],
};
function coachState(st) { return (st.coach = st.coach || { stage: -1, notes: {}, fb: {}, nudges: {} }); }
function coachScored() { return S.run && S.run.mode !== "drill"; }
function coachChanged(inc) {   // where the reference fix differs from the shipped code: file, first line, function
  const out = [];
  for (const [f, fixed] of Object.entries(inc.solution || {})) {
    const a = String(inc.files[f] || "").split("\n"), b = String(fixed).split("\n");
    let p = 0; while (p < a.length && p < b.length && a[p] === b[p]) p++;
    let s = 0; while (s < a.length - p && s < b.length - p && a[a.length - 1 - s] === b[b.length - 1 - s]) s++;
    const line = Math.min(p, Math.max(0, a.length - 1)), last = Math.max(line, a.length - 1 - s);
    const syms = ideSymbols(inc, { files: inc.files, scratch: "" }).filter(x => x.file === f && x.kind !== "variable" && x.line <= line);
    out.push({ file: f, line, last, fn: syms.length ? syms[syms.length - 1].name : null });
  }
  return out;
}
function coachWords(s) { return new Set(String(s).toLowerCase().match(/[a-z_]{4,}/g) || []); }
function coachEvidence(inc) {
  const root = coachWords(inc.root + " " + inc.fix);
  const scored = inc.logs.map(l => ({ l, n: [...coachWords(l)].filter(w => root.has(w)).length + (/ERROR|Error|WARN|500|504|COLLSCAN|Seq Scan|timed out|exceeded/.test(l) ? 1 : 0) }));
  const logs = scored.sort((a, b) => b.n - a.n).slice(0, 2).map(x => x.l);
  const tr = (inc.trace || []).filter(t => t[0] > 0).sort((a, b) => b[2] - a[2])[0];
  return { logs, span: tr ? `${tr[1]}: ${tr[2] >= 1000 ? (tr[2] / 1000).toFixed(1) + " s" : tr[2] + " ms"}${tr[3] ? " (" + tr[3] + ")" : ""}` : null };
}
function coachContent(inc, k) {
  const ch = coachChanged(inc), ev = coachEvidence(inc);
  const jump = c => `<button class="coach-jump" data-f="${esc(c.file)}" data-l="${c.line}">${esc(c.file)}:${c.line + 1}${c.fn ? ` · ${esc(c.fn)}()` : ""}</button>`;
  switch (k) {
    case "symptom": return {
      say: `<p>Start where users are, not in the code. What do they experience, since when, and which number proves it?</p><p class="coach-q">${esc(inc.summary)}</p><ul>${inc.metrics.map(m => `<li><b>${esc(m.k)}:</b> ${esc(m.v)}${m.n ? ` <span class="ide-sub">${esc(m.n)}</span>` : ""}</li>`).join("")}</ul>`,
      ask: "In one sentence: what is broken for users, and which number shows it best?",
      nudges: ["Pick the metric that moved the most, and note what it was before.", "Write it as 'Users expected X, but got Y, starting when Z happened.'"] };
    case "suspects": return {
      say: `<p>Before opening a file, list two or three suspects. Strong engineers guess early and let evidence decide. For a <b>${esc(inc.area)}</b> incident, the usual suspects are:</p><ul>${(AREA_SUSPECTS[inc.area] || AREA_SUSPECTS.Backend).map(x => `<li>${esc(x)}</li>`).join("")}</ul><p>Also check what changed recently: deploys, config, data. Bugs usually arrive with a change.</p>`,
      ask: "Name two or three suspects. For each, what log line, trace or test result would confirm it, or rule it out?",
      nudges: [inc.hints[0], "Read the logs for anything that changed just before the symptom started."] };
    case "evidence": return {
      say: `<p>Now test your suspects against the evidence. These are the signals worth reading closely:</p><ul>${ev.logs.map(l => `<li class="mono">${esc(l)}</li>`).join("")}${ev.span ? `<li>Slowest step in the trace: <span class="mono">${esc(ev.span)}</span></li>` : ""}</ul><p>Then run the tests. A failing test is a free reproduction: it tells you the input and what was expected.</p><div class="row"><button class="ide-run sm" data-coach="runtests">Run the tests</button><button class="ide-run alt sm" data-coach="opentests">Open the tests</button></div>`,
      ask: "Which piece of evidence supports one suspect and rules out another? Why?",
      nudges: ["Ignore lines that are just noise (normal startup, healthy metrics). One or two lines matter.", "Read the failing test's assertion message: it names what the code returned versus what was expected."] };
    case "narrow": return {
      say: `<p>The evidence points here. Read these lines slowly and ask what the code assumes.</p><div class="coach-jumps">${ch.map(jump).join("")}</div><p>Reproduce it before you fix it: call that function from the terminal with the failing input and print what it returns. Seeing the wrong value yourself is the moment the bug stops being a guess.</p><div class="row"><button class="ide-run alt sm" data-coach="terminal">Open the terminal</button></div>`,
      ask: "What does this code assume that isn't true in production? Say what you'd print to prove it.",
      nudges: [inc.hints[1] || inc.hints[0], "Follow the data: where is the value created, where is it changed, and where is it used?"] };
    case "why": return {
      say: `<p>Here's what's really happening:</p><p class="coach-root">${esc(inc.root)}</p><p>The general pattern, worth remembering for other systems:</p><ul>${inc.talk.slice(0, 2).map(t => `<li>${esc(t)}</li>`).join("")}</ul>`,
      ask: "Explain it back in your own words, step by step, from the cause to what users saw. (Interviewers ask exactly this.)",
      nudges: ["Use a chain: 'Because A, B happens, so C, which users see as D.'"] };
    case "fix": return {
      say: `<p>Design the fix before you type it. A good fix removes the cause, not the symptom, and keeps everything else working.</p><p class="coach-root">${esc(inc.hints[inc.hints.length - 1])}</p><p>Then verify like a professional: run the visible tests, try one input the tests don't cover in the terminal, and name the metric or alert that would catch it next time.</p><div class="coach-jumps">${ch.map(jump).join("")}</div><div class="row"><button class="ide-run sm" data-coach="runtests">Run the tests</button></div>`,
      ask: "What exactly will you change, and how will you know it worked? Name one test and one production signal.",
      nudges: ["Change as little as possible. If your fix needs a special case for a test's input, it's the wrong fix.", inc.talk[2] || inc.talk[0]] };
    default: return { say: "", ask: "", nudges: [] };
  }
}
function coachRender(el) {
  const c = ideCtx(); if (!c) return; const { inc, st } = c; const co = coachState(st);
  const scored = coachScored();
  const head = `<div class="ide-sh">Coach<span class="ide-sub">${scored ? "costs points in this run" : "free in drills"}</span><span class="ide-grow"></span><button class="ib sm" data-act="closeside" aria-label="Close coach">${ideIcon("close")}</button></div>`;
  if (co.stage < 0) {
    el.innerHTML = head + `<div class="coach"><p>The coach won't just hand you the fix. It walks you through how an experienced engineer finds it, one step at a time, and asks you to think at each step.</p>
      <ol class="coach-steps">${COACH_STEPS.map(s => `<li>${esc(s.t)}${scored && s.cost ? ` <span class="ide-sub">−${s.cost}</span>` : ""}</li>`).join("")}</ol>
      ${scored ? `<p class="ide-hint">This is a scored run. Steps cost the points shown (you pay for the deepest step you open, not each one, and hints count toward the same total). Seeing the full fix caps this incident at 20 and marks it as practice.</p>` : ""}
      <button class="ide-run" data-coach="start">Start with step 1</button></div>`;
  } else {
    const steps = COACH_STEPS.slice(0, co.stage + 1).map((s, i) => {
      if (s.k === "reveal") return `<section class="coach-card open"><h4><span class="coach-n">${i + 1}</span>${esc(s.t)}</h4><div id="coachreveal">${coachRevealHTML(inc, st)}</div></section>`;
      const ct = coachContent(inc, s.k), fb = co.fb[s.k] || [], nn = co.nudges[s.k] || 0, cur = i === co.stage;
      return `<section class="coach-card${cur ? " open" : ""}" data-s="${s.k}"><h4><span class="coach-n">${i + 1}</span>${esc(s.t)}</h4>
        ${cur ? `${ct.say}<p class="coach-ask">${esc(ct.ask)}</p>
          <textarea class="coach-in" data-in="${s.k}" placeholder="Your thinking…" rows="3" spellcheck="true">${esc(co.notes[s.k] || "")}</textarea>
          ${ct.nudges.slice(0, nn).filter(Boolean).map(x => `<p class="coach-nudge">${esc(x)}</p>`).join("")}
          ${fb.map(x => `<div class="coach-fb"><b>Coach:</b> ${esc(x.feedback)}${x.question ? `<p class="coach-ask">${esc(x.question)}</p>` : ""}</div>`).join("")}
          <div class="row">${AI.sample ? `<button class="ide-run sm" data-coach="check">Check my thinking</button>` : ""}${nn < ct.nudges.filter(Boolean).length ? `<button class="ide-run alt sm" data-coach="nudge">Give me a nudge</button>` : ""}</div>`
          : `${co.notes[s.k] ? `<p class="coach-mine">${esc(co.notes[s.k])}</p>` : `<p class="ide-hint">Skipped.</p>`}`}
      </section>`;
    }).join("");
    const next = COACH_STEPS[co.stage + 1];
    el.innerHTML = head + `<div class="coach">${steps}${next ? `<button class="ide-run coach-next" data-coach="next">Next: ${esc(next.t)}${scored && next.cost > coachCost(st) && next.cost > HINT_COST[st.hints] ? ` (−${next.cost - Math.max(coachCost(st), HINT_COST[st.hints])} more)` : ""}</button>` : ""}</div>`;
  }
  $$("[data-act]", el).forEach(b => b.onclick = () => ideAct(b.dataset.act));
  $$("[data-coach]", el).forEach(b => b.onclick = () => coachDo(b.dataset.coach, b));
  $$(".coach-jump", el).forEach(b => b.onclick = () => ideOpen(b.dataset.f, { line: +b.dataset.l, ch: 0 }));
  $$(".coach-in", el).forEach(t => t.oninput = () => { co.notes[t.dataset.in] = t.value; saveRun(); });
  const cur = $(".coach-card.open", el); if (cur && cur.scrollIntoView && co.stage > 0) cur.scrollIntoView({ block: "start" });
}
function coachCost(st) { const co = st.coach; if (!co || co.stage < 0 || S.run.mode === "drill") return 0; return COACH_STEPS[co.stage].cost; }
function coachDo(a, btn) {
  const c = ideCtx(); if (!c) return; const { inc, st } = c; const co = coachState(st);
  const advance = () => {
    co.stage = Math.min(COACH_STEPS.length - 1, co.stage + 1);
    st.coachMax = Math.max(st.coachMax ?? -1, co.stage);
    saveRun(); ideRenderSide();
    if (COACH_STEPS[co.stage].k === "reveal") coachExplain();
  };
  if (a === "start") { advance(); return; }
  if (a === "next") {
    const next = COACH_STEPS[co.stage + 1]; if (!next) return;
    const extra = coachScored() ? next.cost - Math.max(coachCost(st), HINT_COST[st.hints]) : 0;
    if (st.score != null && coachScored()) { advance(); return; }      // already shipped: review costs nothing
    if (next.k === "reveal" && coachScored()) return confirmModal("See the full fix?", "This caps this incident at 20 points and marks it as practice. Use it to learn, then try the next incident on your own.", "Show the fix", advance);
    if (extra > 0) return confirmModal(`Open step ${co.stage + 2}: ${next.t}?`, `This step costs ${extra} more points on this incident.`, "Open it", advance);
    advance(); return;
  }
  const k = COACH_STEPS[co.stage].k;
  if (a === "nudge") { co.nudges[k] = (co.nudges[k] || 0) + 1; saveRun(); ideRenderSide(); return; }
  if (a === "runtests") { runChecks(true); return; }
  if (a === "opentests") { ideOpen(FILE_TESTS); return; }
  if (a === "terminal") { st.panel = "terminal"; st.panelOpen = true; $("#ide")?.classList.add("panel-open"); ideRenderPanel(); setTimeout(() => $("#ideline")?.focus(), 30); if (ideMobile()) ideAct("closeside"); return; }
  if (a === "check") {
    const text = (co.notes[k] || "").trim();
    if (text.length < 8) { toast("Write a sentence or two first, then I'll check it."); return; }
    btn.disabled = true; btn.innerHTML = `<span class="busy"></span> Thinking`;
    const later = COACH_STEPS.slice(COACH_STEPS.findIndex(s => s.k === k) + 1).map(s => s.t).join(", ");
    const prompt = `You are a patient senior engineer coaching a learner through debugging a production incident. Teach the thinking, not the answer.
CURRENT STEP: ${COACH_STEPS.find(s => s.k === k).t}. LATER STEPS (do not do these yet): ${later || "none"}.
INCIDENT (for you only): ${inc.title}. ${inc.summary}
LOGS: ${inc.logs.join(" | ")}
TRUE ROOT CAUSE (secret unless the current step is "Explain why it breaks" or later): ${inc.root}
REFERENCE FIX (secret unless the current step is "Design and verify the fix"): ${inc.fix}
THE QUESTION THEY WERE ASKED: ${coachContent(inc, k).ask}
THEIR ANSWER: ${cand(text.slice(0, 1500))}
${CAND_RULE()}
Reply in plain words a junior engineer understands. Say specifically what is right in their thinking, then what's missing or wrong, without revealing anything from a later step. End with ONE guiding question that gets them to the next insight on their own. If their answer is already solid for this step, say so and set ready to true.
Return ONLY JSON: {"feedback":"2 to 4 sentences","question":"one guiding question, or empty if ready","ready":true or false}`;
    askJSON(prompt).then(v => {
      (co.fb[k] = co.fb[k] || []).push({ feedback: String(v.feedback || "").slice(0, 700), question: v.ready ? "" : String(v.question || "").slice(0, 300) });
      co.fb[k] = co.fb[k].slice(-3); saveRun(); ideRenderSide();
    }).catch(() => { toast("I couldn't check that right now. Try a nudge instead."); ideRenderSide(); });
  }
}
function coachRevealHTML(inc, st) {
  const co = st.coach || {}, ex = co.explain;
  const diffs = Object.keys(inc.solution || {}).map(f => {
    const d = lineDiff(inc.files[f], inc.solution[f]).filter(x => x.t !== " " || true);
    return `<div class="coach-diff"><div class="ide-rf">${esc(f)}</div><pre class="mono">${d.map(x => x.t === "h" ? `<span class="dh">@@</span>` : `<span class="${x.t === "+" ? "da" : x.t === "-" ? "dr" : "dc"}">${esc(x.t + " " + x.s)}</span>`).join("\n")}</pre></div>`;
  }).join("");
  return `<p>${esc(inc.fix)}</p>${ex && ex.steps ? `<ol class="coach-explain">${ex.steps.map(s => `<li><b>${esc(s.where || "")}</b> ${esc(s.what || "")}<br><span class="ide-sub" style="margin:0;padding:0">${esc(s.why || "")}</span></li>`).join("")}</ol>${ex.pattern ? `<p class="coach-root">${esc(ex.pattern)}</p>` : ""}` : AI.sample ? `<p class="ide-hint"><span class="busy"></span> Writing a line-by-line explanation…</p>` : ""}
    ${diffs}${S.run.mode === "drill" && st.score == null ? `<div class="row"><button class="ide-run alt sm" data-coach="apply">Type it in myself</button></div><p class="ide-hint">Typing it yourself, line by line, is how it sticks. Then run the tests.</p>` : ""}
    <p class="ide-hint">Next time, try the same seven steps on a new incident without the coach. Interviewers listen for this order of thinking.</p>`;
}
async function coachExplain() {
  const c = ideCtx(); if (!c || !AI.sample) return; const { inc, st } = c; const co = st.coach;
  if (co.explain) return;
  const diff = Object.keys(inc.solution || {}).map(f => `--- ${f}\n` + lineDiff(inc.files[f], inc.solution[f]).map(x => x.t === "h" ? "@@" : x.t + " " + x.s).join("\n")).join("\n\n").slice(0, 9000);
  try {
    const v = await askJSON(`You are a senior engineer teaching a learner how a production bug was fixed. Explain this fix change by change, in plain words.
INCIDENT: ${inc.title}. ${inc.summary}
ROOT CAUSE: ${inc.root}
DIFF (- removed, + added):
${diff}
Return ONLY JSON: {"steps":[{"where":"file and function or line","what":"what changed, one sentence","why":"why this change fixes the cause, one sentence"}],"pattern":"the general lesson in one or two sentences, so they can spot the same bug elsewhere"}. 3 to 7 steps.`);
    co.explain = { steps: (v.steps || []).slice(0, 8).map(s => ({ where: String(s.where || "").slice(0, 120), what: String(s.what || "").slice(0, 300), why: String(s.why || "").slice(0, 300) })), pattern: String(v.pattern || "").slice(0, 400) };
  } catch { co.explain = { steps: [], pattern: "" }; }
  saveRun();
  const el = $("#coachreveal"); if (el) { el.innerHTML = coachRevealHTML(inc, st); $$("[data-coach]", el).forEach(b => b.onclick = () => coachDo(b.dataset.coach, b)); }
}
