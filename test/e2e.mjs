import { JSDOM } from "jsdom";
import { loadPyodide } from "pyodide";
import fs from "fs";
const SITE = "../frontend/";
const html = fs.readFileSync(SITE + "index.html", "utf8").replace(/<script src=[^>]*><\/script>/g, "");
const dom = new JSDOM(html, { url: "https://bp.test/#home", runScripts: "outside-only", pretendToBeVisual: true });
const w = dom.window;
w.focus = () => {}; // jsdom has no window.focus; CodeMirror calls it
const errors = [];
w.addEventListener("error", e => errors.push(e.message));
w.console.error = (...a) => errors.push(a.join(" "));
w.matchMedia = () => ({ matches: process.argv.includes("mobile"), addListener() {}, removeListener() {} });
w.ResizeObserver = class { observe() {} disconnect() {} };
w.scrollTo = () => {};
w.URL.createObjectURL = () => "blob:x";
w.CSS = { escape: s => s };
let py = null;
const pyReady = (async () => { py = await loadPyodide(); })();
w.Worker = class {
  constructor() { this.onmessage = null; }
  async postMessage(m) {
    await pyReady; if (this.dead) return;
    try {
      if (m.type === "init") { py.runPython(m.harness); setTimeout(() => this.onmessage({ data: { type: "ready" } }), 0); return; }
      py.globals.set("_f", JSON.stringify(m.files)); py.globals.set("_t", m.tests); py.globals.set("_l", m.label); py.globals.set("_o", JSON.stringify(m.owned || null));
      const out = await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l, json.loads(_o)))");
      !this.dead && this.onmessage({ data: { type: "result", id: m.id, result: JSON.parse(out) } });
    } catch (e) { this.onmessage({ data: { type: "error", id: m.id, error: String(e) } }); }
  }
  terminate() { this.dead = true; }
};
const calls = { sample: 0, tts: 0 };
const AI_MODE = process.argv[2] || "ai";
const sample = async (input) => String(input).includes("friendly senior engineer") ? (calls.sample++, { text: "This function builds the search index from the documents and gives it back. It is the bug: it should use the other model. The test then asks it questions." }) : ({ text: JSON.stringify(await sample.json(input)) });
let evalN = 0;
sample.json = async (prompt) => {
  calls.sample++;
  if (prompt.includes("coaching a learner through debugging")) return { feedback: "You found the right metric. What changed just before it moved?", question: "Which deploy lines up with the drop?", ready: false };
  if (prompt.includes("teaching a learner how a production bug was fixed")) return { steps: [{ where: "retriever.py retrieve()", what: "Embed the query with the index's model.", why: "Vectors from different models can't be compared." }], pattern: "Keep both sides of a comparison on the same model." };
  if (prompt.includes("timed production-incident hiring simulation")) return { rootCause: 10, fixQuality: 10, prevention: 10, debugApproach: 10, verdict: "Found the real cause and fixed it cleanly.", strengths: ["Correct root cause"], gaps: ["Mention alerting"], followUp: "Why not raise the recursion limit?" };
  if (prompt.includes("asks you:")) return { reply: "We run a nightly eval on 400 graded answers.", score: 8, strengths: ["Asked about evals"], gaps: [], better: "Ask about on-call." };
  if (prompt.includes("Decide your next move")) { evalN++; return { decision: evalN % 2 ? "follow_up" : "next", follow_up: "Can you give me a concrete number?", reaction: "Okay.", memo: "claims p95 cut" }; }
  if (prompt.includes("deep-dive questions about THEIR")) return { questions: ["Tell me about the RAG service you built: why pgvector?", "What broke first in production?"] };
  if (prompt.includes("You are now scoring")) return { covered: [0, 1], score: 7, dims: { correctness: 7, depth: 6, clarity: 8, evidence: 5 }, strengths: ["Clear"], gaps: ["No numbers"], better: "I would ..." };
  if (prompt.includes("MAIN QUESTION")) { evalN++; return { score: 6 + (evalN % 3), dims: { correctness: 7, depth: 6, clarity: 8, evidence: 5 }, strengths: ["Clear"], gaps: ["No numbers"], decision: evalN % 2 ? "follow_up" : "next", follow_up: "Can you give me a concrete number?", reaction: "Okay.", better: "I would ..." }; }
  if (prompt.includes("Grade the candidate's answer")) return { score: 7, dims: { correctness: 7, depth: 7, clarity: 7, evidence: 6 }, gaps: ["x"], better: "y" };
  return {};
};
const tts = { speak: async () => { calls.tts++; }, stop() {}, onState() {} };
w.claude = { use: async n => AI_MODE === "ai" ? ({ sample, tts }[n] ?? null) : null };
if (process.argv[3] === "cm") { w.document.createRange = () => ({ setEnd() {}, setStart() {}, getBoundingClientRect: () => ({ right: 0 }), getClientRects: () => ({ length: 0, left: 0, right: 0 }) }); w.eval(fs.readFileSync("node_modules/codemirror/lib/codemirror.js", "utf8")); w.eval(fs.readFileSync("node_modules/codemirror/mode/python/python.js", "utf8"));
  for (const a of ["search/searchcursor", "dialog/dialog", "search/search", "search/jump-to-line", "selection/active-line", "edit/matchbrackets", "edit/closebrackets", "comment/comment", "fold/foldcode", "fold/foldgutter", "fold/indent-fold", "hint/show-hint"]) w.eval(fs.readFileSync(`node_modules/codemirror/addon/${a}.js`, "utf8")); }
for (const f of ["config.js", "platform.js", "incidents.js", "bank.js", "app.js"]) { let src = fs.readFileSync(SITE + f, "utf8"); if (f === "app.js") { const i = src.lastIndexOf("}"); src = src.slice(0, i) + "\nwindow.__t = { get S() { return S; }, byId, coachChanged, scrubHint, coachSuspects, pickVariant, baseId, ideSymbols, ideImports, ideText, ideDefinition, ideGoToDef, idePalette };\n" + src.slice(i); } w.eval(src + "\n//# sourceURL=" + f); }
const E = expr => w.eval("(function(){ with (window.__t) { return (" + expr + "); } })()");

const $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const hash = () => w.location.hash;
const go = async h => { w.location.hash = h; await sleep(80); };
const click = async (s, ms = 60) => { const el = typeof s === "string" ? $(s) : s; if (!el) throw new Error("missing " + s + "\n" + $("#app").textContent.slice(0, 400)); el.click(); await sleep(ms); };
const waitFor = async (fn, ms = 60000, label = "") => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (fn()) return; await sleep(100); } throw new Error("timeout waiting " + label + "\n" + $("#app").textContent.slice(0, 600)); };
const step = m => console.log("*", m);
const setCode = v => { const ta = $("#fb"); if (ta) { ta.value = v; ta.dispatchEvent(new w.Event("input")); } else $(".CodeMirror").CodeMirror.setValue(v); };
const curFile = () => E("S.run.inc[S.run.cur].file");
const openFile = async f => {
  let it = $$("#ideside .ide-item").find(b => b.dataset.f === f);
  if (!it) { await click('[data-act="files"]'); it = $$("#ideside .ide-item").find(b => b.dataset.f === f); }
  if (!it) throw new Error("no explorer item for " + f);
  await click(it, 80);
  if (curFile() !== f) throw new Error("file did not open: " + f);
};
const closeModal = async () => { const y = $("#cy"); if (y) { y.click(); await sleep(100); } };

try {
  await sleep(200);
  step("home: " + $("h1").textContent.trim().slice(0, 30) + " | ticker " + !!$(".tk-title"));
  for (const v of ["drills", "bank", "progress", "practice--rag", "bank--agents"]) { await go(v); if (!$("#app").textContent.trim()) throw new Error("empty " + v); step("view " + v + " ok"); }

  // flashcard grade path
  await go("practice--rag");
  $("#fa").value = "RAG retrieves chunks then generates an answer grounded in them, with citations.";
  if ($("#fgrade")) { await click("#fgrade", 200); step("flashcard graded: " + ($("#fout .score") || {}).textContent); }
  else { await click("#fshow"); step("flashcard model shown"); }
  await click("#fout [data-r]");

  await go("sim");
  await click('#smode button[data-v="r1"]'); $("#scount").value = "2"; $("#sname").value = "Akhilan";
  await click("#sgo", 200);
  step("intro: " + $("h2").textContent);
  await click("#begin", 200);
  const ids = () => $$("#ilist button").map(b => b.dataset.id);
  step("console incidents: " + ids().join(", "));
  const INC = Object.fromEntries(w.INCIDENTS.map(i => [i.id, i]));
  for (const [k, id] of ids().entries()) {
    $$("#ilist button")[k].click(); await sleep(80);
    await click('.tab[data-t="patch"]');
    for (const f of Object.keys(INC[id].solution)) {
      await openFile(f); setCode(INC[id].solution[f]);
    }
    if (k === 0) {
      await openFile("__scratch"); setCode("print('hello from scratch', 6*7)");
      await click("#runscr"); await waitFor(() => $("#ideterm pre"), 60000, "scratch");
      step("scratch output: " + $("#ideterm pre").textContent.trim());
      { const l = $("#ideline"); l.value = "print(sum(range(5)))"; l.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true })); }
      await waitFor(() => $$("#ideterm pre").length >= 2, 60000, "terminal line");
      step("terminal line: " + $$("#ideterm pre").pop().textContent.trim());
      await click('[data-act="search"]'); { const q = $("#idesq"); q.value = "def "; q.dispatchEvent(new w.Event("input")); }
      await sleep(300);
      await waitFor(() => $$(".ide-hit").length > 0, 3000, "search hits");
      { const nh = $$(".ide-hit").length; const hit = $$(".ide-hit")[0]; const hf = hit.dataset.f; await click(hit, 150);
        step(`search: ${nh} hits, opened ${curFile()} (expected ${hf}) | tabs ${$$("#idetabs .ide-tab").length}`); }
      E('idePalette("#")'); await sleep(60);
      { const pi = $("#palin"); const sym = (E("ideSymbols(byId[S.run.cur], S.run.inc[S.run.cur])").find(s => s.kind === "function") || {}).name; pi.value = "#" + sym; pi.dispatchEvent(new w.Event("input")); pi.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true })); await sleep(150);
        step("palette #" + sym + " -> " + curFile() + ":" + ((E("S.run.inc[S.run.cur].pos[S.run.inc[S.run.cur].file]") || {}).line + 1)); }
      await click('[data-act="outline"]'); step("outline items: " + $$("#ideside .ide-hit").length);
      { const d = E(`(() => { const inc = byId[S.run.cur], st = S.run.inc[S.run.cur]; for (const own of inc.owned) { const imp = ideImports(ideText(inc, st, own)); const name = Object.keys(imp).find(n => imp[n].name); if (name) return [own, name, ideDefinition(inc, st, name, null, own, 0)]; } return null; })()`);
        step("definition resolver: " + (d ? `${d[0]}: ${d[1]} -> ${d[2] && d[2].file}:${d[2] && d[2].line + 1}` : "no from-imports in owned files")); }
      if ($(".CodeMirror")) {
        const own = INC[id].owned.find(f => /^from \w+ import \w/m.test(INC[id].files[f]));
        if (own) { await openFile(own); const cmi = $(".CodeMirror").CodeMirror; const ln = cmi.getValue().split("\n").findIndex(l => /^from \w+ import \w/.test(l)); const L = cmi.getLine(ln); cmi.setCursor({ line: ln, ch: L.indexOf("import ") + 8 }); E("ideGoToDef()"); await sleep(200);
          step(`F12 from ${own}:${ln + 1} -> ${curFile()}:${(E("S.run.inc[S.run.cur].pos[S.run.inc[S.run.cur].file]") || {}).line + 1}`); await click('[data-act="back"]', 150); step("back -> " + curFile()); }
      }
      if ($('[data-act="files"]') && !$("#ideside .ide-item")) await click('[data-act="files"]');
      const ro = $$("#ideside .ide-item").find(b => !INC[id].owned.includes(b.dataset.f) && !b.dataset.f.startsWith("__"));
      if (ro) { await click(ro); step("platform file read-only: " + (!!$("#fb[readonly]") || !!($(".CodeMirror") && $(".CodeMirror").CodeMirror.getOption("readOnly")))); }
    }
    const firstOwned = INC[id].owned[0]; await openFile(firstOwned);
    if (k === 1) { await click('[data-act="coach"]'); await click('[data-ctab="bug"]'); await click('[data-coach="start"]'); await click('[data-coach="next"]'); await click('[data-coach="next"]'); const m = $("[role=dialog]"); step("coach step 3 in a scored run asks first: " + !!m + " " + (m ? m.textContent.slice(0, 60) : "")); await closeModal(); await click('[data-act="closecoach"]'); }
    await click("#run");
    await waitFor(() => $("#out .pill"), 60000, "checks");
    step(id + ": run checks -> " + $("#out .pill").textContent);
    await click('.tab[data-t="ship"]');
    const note = $("#note"); note.value = "The root cause was " + INC[id].root + " I proved it with the failing check. Then the fix passed."; note.dispatchEvent(new w.Event("input"));
    const pv = $("#prev"); pv.value = INC[id].talk.join(" "); pv.dispatchEvent(new w.Event("input"));
    await click("#submit");
    await waitFor(() => $(".score"), 60000, "ship");
    step(id + ": shipped score " + $(".score").textContent + " " + (() => { try { return JSON.stringify(E("S.run").inc[id].parts); } catch (e) { return ""; } })());
    await sleep(500);
    if (k < 1) { const m = $(".modal"); if (m) m.remove(); }
  }
  await sleep(300);
  if (!$("#cy")) await click("#endr");
  await closeModal();
  await waitFor(() => hash().includes("report"), 30000, "report");
  step("report: " + $(".pill").textContent + " total " + $(".ring b").textContent);

  await go("call");
  await click('#cfmt button[data-v="mixed"]'); await click('#clen button[data-v="25"]');
  const cres = $("#cres"); if (cres) cres.value = "Built a RAG support assistant with FastAPI and pgvector serving 40k questions a month; cut p95 from 6 s to 1.8 s.";
  await click("#cgo", 400);
  step("call started: " + $("#qbox").textContent.slice(0, 80));
  let guard = 0;
  while (hash().includes("call") && guard++ < 40) {
    const ta = $("#ans"); if (!ta) break;
    ta.value = guard === 1 ? "short" : "I would start by measuring, then use caching and evals, for example cutting p95 from 6 s to 1.8 s."; ta.dispatchEvent(new w.Event("input"));
    await click("#send", 150);
    await waitFor(() => !$("#cstat .busy") || hash().includes("report"), 20000, "answer");
    const m = $("[data-r]"); if (m) { m.click(); await sleep(80); }
  }
  await sleep(300);
  step("after call: " + hash() + " | scored cards " + $$(".card .score").length + " | sample calls " + calls.sample + " | tts " + calls.tts);

  await go("sim");
  $("#scount").value = "2"; await click("#sgo", 200); await click("#begin", 200);
  await click("#endr"); await closeModal();
  await waitFor(() => $("#begin"), 60000, "round2 intro");
  step("loop -> round 2 intro: " + $("h2").textContent);
  await click("#begin", 200);
  await click('.tab[data-t="read"]');
  const j = $("#journal"); j.value = "Started with the privacy ticket."; j.dispatchEvent(new w.Event("input"));
  await click("#endr"); await closeModal();
  await waitFor(() => $("#cgo"), 60000, "round3");
  step("loop -> round 3: " + $("h2").textContent);
  await click("#cskip", 300);
  await waitFor(() => hash().includes("report"), 20000, "final report");
  step("loop report total " + $(".ring b").textContent + " rounds: " + $$(".bar span:first-child").map(e => e.textContent).join(", "));

  await go("drill--rag-drift");
  await click("#hint"); await closeModal();
  step("drill hint shown: " + !!$(".hint"));
  // a cheat: patch the platform's cursor so explain() lies. It must lose test credit.
  await go("drill--slow-query"); await sleep(200);
  await click('.tab[data-t="patch"]');
  { const cheat = fs.readFileSync("../incidents/slow-query/cheat/patch-cursor/progress_repo.py", "utf8");
    await openFile("progress_repo.py"); setCode(cheat); }
  await click("#run"); await waitFor(() => $("#out .pill"), 60000, "cheat checks");
  step("cheat checks warn: " + /changes platform code/.test($("#out").textContent));
  await click('#idepanel [data-p="problems"]'); step("problems listed: " + $$(".ide-prob").length + " | first: " + (($(".ide-prob") || {}).textContent || "").slice(0, 90));
  await click('.tab[data-t="ship"]');
  { const n = $("#note"); n.value = "The query was slow because explain showed a collection scan. I made the planner report an index scan."; n.dispatchEvent(new w.Event("input")); }
  await click("#submit"); await waitFor(() => $(".score"), 60000, "cheat ship");
  const cheatTxt = $("#tabbody").textContent;
  step("cheat shipped: score " + $(".score").textContent + " | flagged " + /Integrity flags/.test(cheatTxt));
  if (!/Integrity flags/.test(cheatTxt)) throw new Error("cheat was not flagged");
  if ($(".CodeMirror") || true) {   // navigation in a known incident
    await go("drill--rag-drift"); await sleep(200); await click('.tab[data-t="patch"]');
    await openFile("retriever.py");
    if ($(".CodeMirror")) {
      const cmi = $(".CodeMirror").CodeMirror; const lines = cmi.getValue().split("\n");
      const ln = lines.findIndex(l => /embed\(question/.test(l)); cmi.setCursor({ line: ln, ch: lines[ln].indexOf("embed(") + 2 });
      E("ideGoToDef()"); await sleep(60);
      const at = $(".CodeMirror").CodeMirror.getCursor();
      step(`F12 on embed( -> ${curFile()}:${at.line + 1} "${$(".CodeMirror").CodeMirror.getLine(at.line).trim()}"`);
      if (curFile() !== "embeddings.py") throw new Error("go to definition failed");
      await click('[data-act="back"]', 150); step("back -> " + curFile() + " | crumbs: " + $("#idecrumbs").textContent);
      cmi.setCursor({ line: ln, ch: 4 });
    } else step("F12: textarea fallback (no CodeMirror in this mode)");
    await click('[data-act="coach"]'); step("coach opens on: " + (($('.coach-tabs [aria-selected="true"]') || {}).textContent || "?") + " | map files " + $$(".map-f").length + " | map functions " + $$(".map-sym").length);
    await click('[data-coach="tour"]', 200); step("tour stops: " + E("S.run.inc[S.run.cur].tour.stops.map(s => s.name).join(' > ')") + " | now in " + curFile());
    await click('.tour-nav [data-tour="1"]', 200); step("tour next -> " + curFile() + " | " + (($(".tour-h") || {}).textContent || "").replace(/\s+/g, " ") + " | " + (($(".tour-card > p") || {}).textContent || "").slice(0, 90));
    if ($(".CodeMirror")) step("tour highlight marks: " + $(".CodeMirror").CodeMirror.getAllMarks().length);
    await click('[data-coach="explainhere"]', 120); step("explain: " + (($(".exp-lines") || {}).textContent || "(none)").replace(/\s+/g, " ").slice(0, 140));
    if ($('[data-coach="explainai"]')) { await click('[data-coach="explainai"]', 250); step("explain ai: " + (($(".coach-aiexp") || {}).textContent || "(none)").slice(0, 80)); }
    if ($("#coachq")) { $("#coachq").value = "What does rebuild() return?"; await click('[data-coach="ask"]', 250); step("ask: " + (($(".coach-qa") || {}).textContent || "(none)").slice(0, 100)); }
    await click('[data-coach="tryit"]', 120); await closeModal(); await sleep(300); await waitFor(() => $("#runscr") && !$("#runscr").disabled, 60000, "scratch");
    step("test as a script -> " + curFile() + " | terminal: " + (($(".ide-term") || {}).textContent || "").replace(/\s+/g, " ").slice(-160));
    await click('[data-act="closecoach"]');
    await click('[data-act="coach"]'); await click('[data-ctab="bug"]'); await click('[data-coach="start"]');
    { const t = $('.coach-in[data-in="symptom"]'); t.value = "Users get wrong answers since the refresh; top-1 accuracy dropped."; t.dispatchEvent(new w.Event("input")); }
    if ($('[data-coach="check"]')) { await click('[data-coach="check"]', 200); step("coach feedback: " + (($(".coach-fb") || {}).textContent || "").slice(0, 70)); }
    await click('[data-coach="nudge"]'); step("coach nudge: " + (($(".coach-nudge") || {}).textContent || "").slice(0, 60));
    for (let i = 0; i < 6; i++) { await click('[data-coach="next"]', 80); await closeModal(); if (i === 2) { step("coach narrow step points at: " + $$(".coach-jump").map(b => b.textContent).join(", ")); const jb = $(".coach-jump"); if (jb) { await click(jb, 120); step("coach jump -> " + curFile() + ":" + ($(".CodeMirror") ? $(".CodeMirror").CodeMirror.getCursor().line + 1 : "?")); if (!$('[data-coach="next"]')) { await click('[data-act="coach"]'); step("coach reopened after the jump (phone drawer), still at step " + $$(".coach-card").length); } } } }
    step("coach at: " + (($(".coach-prog-t") || {}).textContent || "?") + " | jumps " + $$(".coach-jump").length + " | diff lines " + $$("#coachreveal .da, #coachreveal .dr").length);
    await sleep(200); step("coach explanation: " + (($(".coach-explain") || {}).textContent || "(none)").slice(0, 80));
    { const j = $(".coach-jump"); if (j) { await click(j, 120); step("coach jump -> " + curFile()); } }
  }
  { const before = E("JSON.stringify(S.prog.inc['slow-query'] || null)"); E("S.prog.inc['slow-query'] = { best: 50, attempts: 1, seen: ['slow-query'], lastVariant: 'slow-query' }");
    const v1 = E("pickVariant('slow-query')"); E("S.prog.inc['slow-query'].seen.push('slow-query~key-order')"); const picks = new Set(); for (let i = 0; i < 20; i++) picks.add(E("pickVariant('slow-query')"));
    step('variants: after the first attempt -> ' + v1 + ' | after both seen -> ' + [...picks].join(', ') + ' | from a variant id -> ' + E("baseId('slow-query~key-order')"));
    E('S.prog.inc["slow-query"] = ' + before + ' || undefined'); }
  { await go("drill--repo-learnbot"); await sleep(200); await click('.tab[data-t="patch"]');
    step("repo round: explorer files " + $$("#ideside .ide-item").length + " | open " + curFile());
    await click("#run"); await waitFor(() => $("#out .pill"), 60000, "repo checks"); step("repo checks: " + $("#out .pill").textContent + " | problems " + ($("#pc-problems") || {}).textContent);
    await click('[data-act="coach"]'); await click('[data-ctab="bug"]'); await click('[data-coach="start"]'); for (let i = 0; i < 3; i++) { await click('[data-coach="next"]', 60); await closeModal(); }
    step("repo coach points at: " + $$(".coach-jump").map(b => b.textContent).join(", ") + " | raw " + JSON.stringify(E("coachChanged(byId[\"repo-learnbot\"])"))); }
  await go("home");
  step("home readiness " + $(".ring b").textContent);
  await go("progress");
  step("progress history rows " + $$("tbody tr").length);
} catch (e) { console.log("FAIL:", e.message); }
console.log(errors.length ? "PAGE ERRORS:\n" + errors.join("\n") : "no page errors");
process.exit(0);
