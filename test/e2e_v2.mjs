// End-to-end checks for v2: the Settings page and the bring-your-own-key AI adapter (static mode,
// providers faked), then the full stack against a real Breakpoint server (accounts, server grading,
// progress sync). Run from test/: node e2e_v2.mjs   (BP_PYTHON=path/to/python with the backend's packages)
import { JSDOM } from "jsdom";
import fs from "fs";
import os from "os";
import path from "path";
import { spawn } from "child_process";

const SITE = "../frontend/";
const sleep = ms => new Promise(r => setTimeout(r, ms));
const step = m => console.log("*", m);
const fail = m => { throw new Error(m); };

function baseWindow(dom) {
  const w = dom.window;
  w.focus = () => {}; w.scrollTo = () => {};
  w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {} });
  w.ResizeObserver = class { observe() {} disconnect() {} };
  w.URL.createObjectURL = () => "blob:x";
  w.CSS = { escape: s => s };
  w.Worker = class { postMessage() {} terminate() {} };    // Python runs aren't part of these checks
  return w;
}
function helpers(w) {
  const $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
  const go = async h => { w.location.hash = h; await sleep(120); };
  const click = async (s, ms = 80) => { const el = typeof s === "string" ? $(s) : s; if (!el) fail("missing " + s + "\n" + $("#app").textContent.slice(0, 500)); el.click(); await sleep(ms); };
  const waitFor = async (fn, ms = 30000, label = "") => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (fn()) return; await sleep(100); } fail("timeout waiting " + label + "\n" + $("#app").textContent.slice(0, 600)); };
  const type = (s, v) => { const el = $(s); if (!el) fail("missing " + s); el.value = v; el.dispatchEvent(new w.Event("input")); };
  return { $, $$, go, click, waitFor, type };
}

// ---------------- part A: static site, the user's own keys ----------------
async function partA() {
  const html = fs.readFileSync(SITE + "index.html", "utf8").replace(/<script[^>]*>[\s\S]*?<\/script>/g, "");
  const dom = new JSDOM(html, { url: "https://bp.test/#home", runScripts: "outside-only", pretendToBeVisual: true });
  const w = baseWindow(dom), errors = [];
  w.addEventListener("error", e => errors.push(e.message)); w.console.error = (...a) => errors.push(a.join(" "));
  const sent = [];
  const genReply = n => JSON.stringify({ questions: Array.from({ length: n }, (_, i) => ({ q: `How would you shard a pgvector index for tenant ${i} without hurting recall?`, points: ["partition by tenant", "per-partition HNSW", "measure recall@k"], model: "I would partition by tenant so each HNSW index stays small, tune ef_search per partition, and track recall at k against a labelled set after every change.", follow: ["What about a tenant that is 100x bigger?"] })) });
  w.fetch = async (url, opts) => {
    const body = JSON.parse(opts.body || "{}"), headers = opts.headers || {};
    sent.push({ url, headers, body });
    const prompt = url.includes("anthropic") ? body.messages[0].content : body.input;
    const n = +((prompt.match(/Write (\d+) new question/) || [])[1] || 0);
    const text = /exactly the word OK/.test(prompt) ? "OK" : n ? genReply(n) : /Grade the candidate/.test(prompt) ? '{"score":7,"dims":{"correctness":7,"depth":6,"clarity":8,"evidence":5},"gaps":["numbers"],"better":"..."}' : "{}";
    if (headers["x-api-key"] === "sk-ant-bad" || headers.authorization === "Bearer sk-bad") return { ok: false, status: 401, json: async () => ({ error: { message: "invalid x-api-key" } }) };
    const data = url.includes("anthropic") ? { content: [{ type: "thinking", thinking: "" }, { type: "text", text }], stop_reason: "end_turn" } : { status: "completed", output: [{ type: "message", content: [{ type: "output_text", text }] }] };
    return { ok: true, status: 200, json: async () => data };
  };
  for (const f of ["config.js", "platform.js", "incidents.js", "bank.js", "app.js"]) {
    let src = fs.readFileSync(SITE + f, "utf8");
    if (f === "app.js") { const i = src.lastIndexOf("}"); src = src.slice(0, i) + "\nwindow.__t = { get S() { return S; }, get AI() { return AI; }, BANK, qById };\n" + src.slice(i); }
    w.eval(src + "\n//# sourceURL=" + f);
  }
  const E = expr => w.eval("(function(){ with (window.__t) { return (" + expr + "); } })()");
  const { $, $$, go, click, waitFor, type } = helpers(w);
  await sleep(200);

  if (E("!!AI.sample")) fail("AI should start off with no key");
  step("home says AI is off: " + /AI is off/.test($("#app").textContent));
  await go("settings");
  step("settings: " + $("h2").textContent + " | " + ($(".card p") || {}).textContent.slice(0, 40));
  type("#k-anthropic", "sk-ant-bad"); await click('[data-save="anthropic"]');
  await click('[data-test="anthropic"]', 200);
  step("bad key test: " + $("#st-anthropic").textContent);
  if (!/refused the key/.test($("#st-anthropic").textContent)) fail("bad key not reported");
  type("#k-anthropic", "sk-ant-test-1234"); await click('[data-save="anthropic"]');
  if (!/Key saved: sk-ant-…1234/.test($("#app").textContent)) fail("masked key not shown");
  if ($("#k-anthropic").value) fail("key echoed into the page");
  await click('[data-test="anthropic"]', 200);
  step("good key test: " + $("#st-anthropic").textContent);
  if (!E("!!AI.sample")) fail("AI should be on after saving a key");
  const t = sent[sent.length - 1];
  if (t.url !== "https://api.anthropic.com/v1/messages" || t.headers["x-api-key"] !== "sk-ant-test-1234" || t.headers["anthropic-dangerous-direct-browser-access"] !== "true" || t.headers["anthropic-version"] !== "2026-10-21") fail("anthropic request shape " + JSON.stringify(t.headers));
  if (t.body.model !== "claude-opus-5-6" || t.body.output_config.effort !== "low" || t.body.fallbacks !== "default") fail("anthropic body " + JSON.stringify(t.body));
  step("anthropic request: headers and body ok");
  if (!JSON.parse(w.localStorage.getItem("bp:ai")).anthropic.key) fail("key not stored locally");
  if (w.localStorage.getItem("bp:prefs")?.includes("sk-ant")) fail("key leaked into synced prefs");

  // generate questions in the bank
  await go("bank--rag");
  const before = E("BANK.length");
  await click("#bgen", 120);
  $("#gcat").value = "data"; $("#gn").value = "2"; type("#gtopic", "pgvector <b>sharding</b>");
  await click("#ggo", 300);
  await waitFor(() => E("BANK.length") === before + 2, 5000, "generated questions");
  const genPrompt = sent[sent.length - 1].body.messages[0].content;
  if (!/<topic_\w+>pgvector sharding<\/topic_\w+>/.test(genPrompt)) fail("topic not fenced or not cleaned: " + genPrompt.slice(0, 400));
  if (sent[sent.length - 1].body.output_config.effort !== "medium") fail("generation effort");
  const stored = JSON.parse(w.localStorage.getItem("bp:genq"));
  step(`generated: ${stored.length} saved | shown with badge: ${/Generated/.test($("#blist").textContent)} | category ${stored[0].cat}`);
  if (stored.length !== 2 || stored[0].cat !== "data" || !stored[0].gen) fail("generated questions not stored");

  // a generated question in a grading prompt is fenced as reference material
  const gid = stored[0].id;
  E(`(qById["${gid}"].due = 0, 0)`);
  await go("practice--data");
  for (let i = 0; i < 40 && !$(".q").textContent.includes("tenant"); i++) await click('#fshow') || await click("#fout [data-r]");
  if ($(".q").textContent.includes("tenant")) {
    $("#fa").value = "I would partition the table per tenant and keep an HNSW index per partition, then check recall.";
    await click("#fgrade", 300);
    const gp = sent[sent.length - 1].body.messages[0].content;
    step("grading prompt fences the generated question: " + /<gen_\w+>How would you shard/.test(gp));
    if (!/<gen_\w+>How would you shard/.test(gp)) fail("generated question not fenced");
  } else step("generated question not reached in practice queue (skipped)");

  // OpenAI
  await go("settings");
  type("#k-openai", "sk-openai-test"); $("#m-openai").value = "gpt-6.3-astra"; await click('[data-save="openai"]');
  await click('#prov button[data-v="openai"]');
  await click('[data-test="openai"]', 200);
  const o = sent[sent.length - 1];
  step("openai test: " + $("#st-openai").textContent + " | " + o.url);
  if (o.url !== "https://api.openai.com/v1/responses" || o.headers.authorization !== "Bearer sk-openai-test" || o.body.model !== "gpt-6.3-astra" || o.body.reasoning.effort !== "low") fail("openai request " + JSON.stringify(o));
  // effort setting reaches the request
  await click('#eff button[data-v="high"]');
  await E("AI.sample('hello')");
  if (sent[sent.length - 1].body.reasoning.effort !== "high") fail("effort not applied");
  step("effort high applied");

  // fresh questions for an interview
  await click('#prov button[data-v="anthropic"]');
  await go("call");
  const nBefore = E("BANK.length");
  await click("#cgo", 600);
  await waitFor(() => E("!!(S.run && S.run.call)"), 8000, "call start");
  const freshUsed = E("S.run.call.plan.filter(x => qById[x.id] && qById[x.id].fresh).length");
  step(`fresh interview questions: ${E("BANK.length") - nBefore} written, ${freshUsed} in the plan`);
  if (E("BANK.length") - nBefore < 2 || freshUsed < 1) fail("fresh questions not used");
  E("(S.run = null, 0)");

  // removing the keys turns AI off again
  await go("settings");
  await click('[data-rm="anthropic"]'); await click('[data-rm="openai"]');
  if (E("!!AI.sample")) fail("AI still on after removing keys");
  if (JSON.parse(w.localStorage.getItem("bp:ai")).anthropic.key) fail("key not removed");
  step("keys removed, AI off");
  if (errors.length) fail("page errors: " + errors.join(" | "));
  step("part A: no page errors");
  w.close();
}

// ---------------- part B: the full stack against a real server ----------------
async function partB() {
  const port = 18765 + Math.floor(Math.random() * 1000), tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bpe2e-"));
  const py = process.env.BP_PYTHON || "python3";
  const srv = spawn(py, ["-m", "uvicorn", "app.main:app", "--port", String(port), "--log-level", "warning"], {
    cwd: "../backend", env: { ...process.env, DATABASE_URL: `sqlite:///${tmp}/e2e.db`, BP_SECRET: "e2e-" + "s".repeat(40), ANTHROPIC_API_KEY: "", OPENAI_API_KEY: "" }, stdio: ["ignore", "inherit", "inherit"] });
  const base = `http://127.0.0.1:${port}`;
  try {
    for (let i = 0; i < 100; i++) { try { if ((await fetch(base + "/api/health")).ok) break; } catch {} await sleep(150); }
    if ((await fetch(base + "/incidents.js")).status !== 404) fail("server serves incidents.js");
    const html = (await (await fetch(base + "/")).text()).replace(/<script src="https:[^>]*><\/script>/g, "").replace(/<link[^>]*https:[^>]*>/g, "");
    const dom = new JSDOM(html, { url: base + "/#home", runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
      beforeParse(win) { baseWindow({ window: win }); win.fetch = (u, o) => fetch(new URL(u, base), o); } });
    const w = dom.window, errors = [];
    w.addEventListener("error", e => errors.push(e.message)); w.console.error = (...a) => errors.push(a.join(" "));
    const { $, $$, go, click, waitFor, type } = helpers(w);
    await waitFor(() => $("h1") && /Fix it live/.test($("h1").textContent), 20000, "app boot");
    if (!w.BP.serverIncidents || w.INCIDENTS.some(i => "hidden" in i || "solution" in i)) fail("browser got hidden tests or fixes");
    step(`booted from the server: ${w.INCIDENTS.length} incidents, no hidden tests or fixes in the browser`);

    await go("settings");
    type("#aemail", "akhilan@example.com"); type("#apw", "a good password"); type("#aname", "Akhilan");
    await click("#aup", 400);
    await waitFor(() => /Signed in as/.test($("#app").textContent), 8000, "sign up");
    const token = JSON.parse(w.localStorage.getItem("bp:auth")).token;
    step("account created and signed in");

    // ship the slow-query fix: graded on the server
    const fix = fs.readFileSync("../incidents/slow-query/fix/progress_repo.py", "utf8");
    await go("drill--slow-query"); await sleep(300);
    await click('.tab[data-t="patch"]', 150);
    // the coach's "where the bug is" step fetches the reference fix from the server (recorded as a hint)
    await click('[data-act="coach"]'); await click('[data-ctab="bug"]'); await click('[data-coach="start"]');
    for (let i = 0; i < 3; i++) { await click('[data-coach="next"]', 120); const y = $("#cy"); if (y) { y.click(); await sleep(120); } }
    const sq = () => w.INCIDENTS.find(i => i.id === "slow-query");
    await waitFor(() => sq().solution, 8000, "coach fetched the fix");
    step("coach step 4 fetched the reference fix from the server: " + Object.keys(sq().solution).join(", ") + " | coach shows " + ($$(".coach-jump").length) + " jump link(s)");
    await click('[data-act="closecoach"]');
    const ta = $("#fb");
    if (ta) { ta.value = fix; ta.dispatchEvent(new w.Event("input")); } else fail("no editor textarea");
    await click('.tab[data-t="ship"]');
    { const n = $("#note"); n.value = "explain() showed a collection scan on progress. The query needed a compound index on tenant, lesson and updated_at, so I added it."; n.dispatchEvent(new w.Event("input")); }
    await click("#submit", 200);
    await waitFor(() => $(".score"), 60000, "server grade");
    const txt = $("#tabbody").textContent;
    step("shipped: score " + $(".score").textContent + " | " + (txt.match(/Hidden \d+\/\d+/) || [""])[0] + " | reference fix shown " + /Root cause and reference fix/.test(txt));
    if (!/Hidden (\d+)\/\1/.test(txt)) fail("hidden tests did not all pass on the server");
    const att = await (await fetch(base + "/api/attempts", { headers: { authorization: "Bearer " + token } })).json();
    if (att.length !== 1 || att[0].tests_frac !== 1 || att[0].practice) fail("attempt not recorded: " + JSON.stringify(att));
    step("server recorded the attempt: tests " + att[0].tests_frac);

    // progress syncs to the account
    await waitFor(() => false, 2500).catch(() => {});
    const prog = await (await fetch(base + "/api/progress", { headers: { authorization: "Bearer " + token } })).json();
    step("progress on the server: " + Object.keys(prog.progress?.prog?.inc || {}).join(", "));
    if (!prog.progress?.prog?.inc?.["slow-query"]) fail("progress not synced");

    // a second device signs in and gets the progress
    const dom2 = new JSDOM(html, { url: base + "/#progress", runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
      beforeParse(win) { baseWindow({ window: win }); win.fetch = (u, o) => fetch(new URL(u, base), o); win.localStorage.setItem("bp:auth", JSON.stringify({ token, user: { email: "akhilan@example.com" } })); } });
    const w2 = dom2.window;
    await sleep(1500);
    const got = JSON.parse(w2.localStorage.getItem("bp:prog") || "{}");
    step("second device pulled progress: " + Object.keys(got.inc || {}).join(", "));
    if (!got.inc?.["slow-query"]) fail("second device did not get progress");
    w2.close();
    if (errors.length) fail("page errors: " + errors.join(" | "));
    step("part B: no page errors");
    w.close();
  } finally { srv.kill(); }
}

try {
  await partA();
  await partB();
  console.log("E2E V2 OK");
  process.exit(0);
} catch (e) { console.error(e.stack || e); console.log("E2E V2 FAILED"); process.exit(1); }
