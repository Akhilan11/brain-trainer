import { JSDOM } from "jsdom";
import { loadPyodide } from "pyodide";
import fs from "fs";
const SITE = "../site/";
const html = fs.readFileSync(SITE + "index.html", "utf8").replace(/<script src=[^>]*><\/script>/g, "");
const dom = new JSDOM(html, { url: "https://bp.test/#home", runScripts: "outside-only", pretendToBeVisual: true });
const w = dom.window;
const errors = [];
w.addEventListener("error", e => errors.push(e.message));
w.console.error = (...a) => errors.push(a.join(" "));
w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {} });
w.ResizeObserver = class { observe() {} disconnect() {} };
w.scrollTo = () => {};
w.URL.createObjectURL = () => "blob:x";
w.CSS = { escape: s => s };
let py = null;
const pyReady = (async () => { py = await loadPyodide(); })();
w.Worker = class {
  constructor() { this.onmessage = null; }
  async postMessage(m) {
    await pyReady;
    try {
      if (m.type === "init") { py.runPython(m.harness); setTimeout(() => this.onmessage({ data: { type: "ready" } }), 0); return; }
      py.globals.set("_f", JSON.stringify(m.files)); py.globals.set("_t", m.tests); py.globals.set("_l", m.label);
      const out = await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l))");
      this.onmessage({ data: { type: "result", id: m.id, result: JSON.parse(out) } });
    } catch (e) { this.onmessage({ data: { type: "error", id: m.id, error: String(e) } }); }
  }
  terminate() {}
};
const calls = { sample: 0, tts: 0 };
const AI_MODE = process.argv[2] || "ai";
const sample = async (input) => ({ text: JSON.stringify(await sample.json(input)) });
let evalN = 0;
sample.json = async (prompt) => {
  calls.sample++;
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
if (process.argv[3] === "cm") { w.document.createRange = () => ({ setEnd() {}, setStart() {}, getBoundingClientRect: () => ({ right: 0 }), getClientRects: () => ({ length: 0, left: 0, right: 0 }) }); w.eval(fs.readFileSync("node_modules/codemirror/lib/codemirror.js", "utf8")); w.eval(fs.readFileSync("node_modules/codemirror/mode/python/python.js", "utf8")); }
for (const f of ["incidents.js", "bank.js", "app.js"]) w.eval(fs.readFileSync(SITE + f, "utf8") + "\n//# sourceURL=" + f);

const $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const hash = () => w.location.hash;
const go = async h => { w.location.hash = h; await sleep(80); };
const click = async (s, ms = 60) => { const el = typeof s === "string" ? $(s) : s; if (!el) throw new Error("missing " + s + "\n" + $("#app").textContent.slice(0, 400)); el.click(); await sleep(ms); };
const waitFor = async (fn, ms = 60000, label = "") => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (fn()) return; await sleep(100); } throw new Error("timeout waiting " + label + "\n" + $("#app").textContent.slice(0, 600)); };
const step = m => console.log("*", m);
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
      const fb = $$(".files button").find(b => b.dataset.f === f); await click(fb);
      const ta = $("#fb"); if (ta) { ta.value = INC[id].solution[f]; ta.dispatchEvent(new w.Event("input")); } else { $(".CodeMirror").CodeMirror.setValue(INC[id].solution[f]); }
    }
    if (k === 0) {
      const sb = $$(".files button").find(b => b.dataset.f === "__scratch"); await click(sb);
      const ta = $("#fb"); ta.value = "print('hello from scratch', 6*7)"; ta.dispatchEvent(new w.Event("input"));
      await click("#runscr"); await waitFor(() => $("#out .res"), 60000, "scratch");
      step("scratch output: " + $("#out pre").textContent.trim());
      const ro = $$(".files button").find(b => b.textContent.includes("ro"));
      if (ro) { await click(ro); step("platform file read-only: " + !!$("#fb[readonly]")); }
    }
    const firstOwned = INC[id].owned[0]; await click($$(".files button").find(b => b.dataset.f === firstOwned));
    await click("#run");
    await waitFor(() => $("#out .pill"), 60000, "checks");
    step(id + ": run checks -> " + $("#out .pill").textContent);
    await click('.tab[data-t="ship"]');
    const note = $("#note"); note.value = "The root cause was " + INC[id].root + " I proved it with the failing check. Then the fix passed."; note.dispatchEvent(new w.Event("input"));
    const pv = $("#prev"); pv.value = INC[id].talk.join(" "); pv.dispatchEvent(new w.Event("input"));
    await click("#submit");
    await waitFor(() => $(".score"), 60000, "ship");
    step(id + ": shipped score " + $(".score").textContent);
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
  await go("home");
  step("home readiness " + $(".ring b").textContent);
  await go("progress");
  step("progress history rows " + $$("tbody tr").length);
} catch (e) { console.log("FAIL:", e.message); }
console.log(errors.length ? "PAGE ERRORS:\n" + errors.join("\n") : "no page errors");
process.exit(0);
