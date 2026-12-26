// ================= IDE: a VS Code-style workspace for every round that shows code =================
// Explorer tree, open-file tabs with their own undo history, go to definition (F12 / Cmd-click), find
// references (Shift-F12), quick open (Cmd-P, @ symbols, # workspace symbols), search across files
// (Cmd-Shift-F), back/forward (Alt-Left/Right), a bottom panel (Problems, Test results, Terminal) and a
// status bar. On phones the sidebar becomes a slide-out drawer and the panel collapses to its tab strip.
const IDE = { docs: new Map(), nav: [], fwd: [], key: "" };
const FILE_TESTS = "__tests", FILE_SCRATCH = "__scratch";
function ideLabel(f) { return f === FILE_TESTS ? "test_visible.py" : f === FILE_SCRATCH ? "scratch.py" : f; }
function ideAllFiles(inc) { return [...Object.keys(inc.files), FILE_TESTS, FILE_SCRATCH]; }
function ideText(inc, st, f) { return f === FILE_TESTS ? inc.tests : f === FILE_SCRATCH ? (st.scratch ?? "") : (st.files[f] ?? ""); }
function ideLocked(st) { return st.score != null && S.run.mode !== "drill"; }
function ideRO(inc, st, f) { return f === FILE_TESTS || (f !== FILE_SCRATCH && (ideLocked(st) || !isOwned(inc, f))); }
function ideMobile() { return matchMedia("(max-width: 760px)").matches || coarse(); }
function ideSymbols(inc, st) {
  const out = [];
  for (const f of ideAllFiles(inc)) {
    const lines = String(ideText(inc, st, f)).split("\n"); let cls = null, clsIndent = -1;
    lines.forEach((ln, i) => {
      const ind = ln.match(/^\s*/)[0].length;
      if (cls && ln.trim() && ind <= clsIndent) cls = null;
      let m;
      if ((m = ln.match(/^(\s*)class\s+(\w+)/))) { out.push({ name: m[2], kind: "class", file: f, line: i, ch: ind, parent: cls, indent: ind }); if (!cls || ind < clsIndent) { cls = m[2]; clsIndent = ind; } }
      else if ((m = ln.match(/^(\s*)(?:async\s+)?def\s+(\w+)/))) out.push({ name: m[2], kind: cls && ind > clsIndent ? "method" : "function", file: f, line: i, ch: ind, parent: cls && ind > clsIndent ? cls : null, indent: ind });
      else if (ind === 0 && (m = ln.match(/^([A-Za-z_]\w*)\s*(?::[^=]+)?=(?!=)/))) out.push({ name: m[1], kind: "variable", file: f, line: i, ch: 0, parent: null, indent: 0 });
    });
  }
  return out;
}
function ideImports(text) {   // name -> module, from "from X import a, b as c" and "import X"
  const map = {};
  for (const m of String(text).matchAll(/^\s*from\s+([\w.]+)\s+import\s+\(?([^\n)]+)/gm)) for (const part of m[2].split(",")) { const [a, b] = part.trim().split(/\s+as\s+/); if (a) map[(b || a).trim()] = { mod: m[1], name: a.trim() }; }
  for (const m of String(text).matchAll(/^\s*import\s+([\w.]+)(?:\s+as\s+(\w+))?/gm)) map[m[2] || m[1]] = { mod: m[1], name: null };
  return map;
}
function ideDefinition(inc, st, word, qual, curFile, curLine) {
  if (!word) return null;
  const syms = ideSymbols(inc, st), files = ideAllFiles(inc);
  const fileOf = mod => files.find(f => f === mod.replace(/\./g, "/") + ".py") || files.find(f => f === mod.split(".").pop() + ".py");
  const top = (f, n) => syms.find(s => s.file === f && s.name === n && !s.parent) || syms.find(s => s.file === f && s.name === n);
  const imports = ideImports(ideText(inc, st, curFile));
  if (qual) {                                 // module.attr or alias.attr
    const q = imports[qual], f = q && !q.name ? fileOf(q.mod) : fileOf(qual);
    if (f) { const s = top(f, word); if (s) return s; }
    const methods = syms.filter(s => s.name === word && s.parent);   // obj.method(): any class's method of that name
    if (methods.length) return methods.find(s => s.file === curFile) || methods.find(s => isOwned(inc, s.file)) || methods[0];
  }
  if (imports[word]) {
    const q = imports[word], f = fileOf(q.mod);
    if (f && !q.name) return { file: f, line: 0, ch: 0 };
    if (f) { const s = top(f, q.name); if (s) return s; return { file: f, line: 0, ch: 0 }; }
  }
  const here = syms.filter(s => s.file === curFile && s.name === word);
  if (here.length) return here.filter(s => s.line <= curLine).pop() || here[0];
  const f = fileOf(word); if (f) return { file: f, line: 0, ch: 0 };
  const any = syms.filter(s => s.name === word);
  return any.find(s => !s.parent && isOwned(inc, s.file)) || any.find(s => !s.parent) || any[0] || null;
}
function ideSearch(inc, st, q, { word = false, cs = false } = {}) {
  if (!q) return [];
  const esc_ = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(word ? `\\b${esc_}\\b` : esc_, cs ? "g" : "gi");
  const hits = [];
  for (const f of ideAllFiles(inc)) String(ideText(inc, st, f)).split("\n").forEach((ln, i) => { re.lastIndex = 0; const m = re.exec(ln); if (m) hits.push({ file: f, line: i, ch: m.index, len: m[0].length, text: ln }); });
  return hits.slice(0, 300);
}
function ideCrumbs(inc, st, f, line) {
  const syms = ideSymbols(inc, st).filter(s => s.file === f && s.kind !== "variable" && s.line <= line);
  const lines = String(ideText(inc, st, f)).split("\n"); const chain = [];
  for (const s of syms.reverse()) {
    if (chain.length && s.indent >= chain[0].indent) continue;
    const body = lines.slice(s.line + 1, line + 1); const inside = line === s.line || body.every(l => !l.trim() || l.match(/^\s*/)[0].length > s.indent);
    if (inside) chain.unshift(s);
    if (s.indent === 0) break;
  }
  return chain.map(s => s.name);
}
function ideProblems(inc, st) {
  const out = [], files = Object.keys(inc.files);
  const where = trace => {   // last frame in one of the incident's files
    const fr = [...String(trace || "").matchAll(/File "[^"]*?([\w.]+\.py)", line (\d+)/g)].map(m => ({ f: m[1], line: +m[2] - 1 }));
    const own = fr.filter(x => files.includes(x.f)); const t = fr.filter(x => /^test_/.test(x.f));
    const pick = own.pop() || t.pop();
    return pick ? { file: files.includes(pick.f) ? pick.f : FILE_TESTS, line: pick.line } : {};
  };
  for (const fl of lintPatch(inc, runFiles(S.run.cur))) out.push({ sev: "warn", text: fl, file: fl.split(":")[0] });
  const lo = st.lastOut;
  if (lo && lo.error) out.push({ sev: "err", text: (lo.title ? lo.title + ": " : "") + String(lo.error).split("\n").filter(Boolean).slice(-1)[0], ...where(lo.error) });
  if (lo && lo.results) for (const r of lo.results.filter(x => !x.pass)) out.push({ sev: "err", text: `${r.doc || r.name}: ${String(r.msg || "").split("\n")[0].slice(0, 160)}`, ...where(r.trace) });
  if (lo && lo.tamper && lo.tamper.length) out.push({ sev: "err", text: "Your patch changes platform code at runtime: " + lo.tamper.slice(0, 3).join(", ") });
  return out;
}
function ideIcon(n) {
  const p = { files: "M4 3h6l2 2h8v14H4z", search: "M10 4a6 6 0 1 1 0 12a6 6 0 0 1 0-12zM15 15l5 5", outline: "M4 6h16M8 12h12M8 18h12M4 12h1M4 18h1", run: "M7 5l12 7l-12 7z", def: "M5 12h11M12 7l5 5l-5 5", back: "M15 6l-6 6l6 6", fwd: "M9 6l6 6l-6 6", menu: "M4 7h16M4 12h16M4 17h16", close: "M6 6l12 12M18 6L6 18", term: "M5 7l5 5l-5 5M12 18h7", play2: "M6 5l12 7l-12 7z" }[n];
  return `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="${p}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}
function ideState(st, inc) {
  if (!st.file || !ideAllFiles(inc).includes(st.file)) st.file = inc.open || Object.keys(inc.files)[0];
  st.tabs = (st.tabs || []).filter(f => ideAllFiles(inc).includes(f));
  if (!st.tabs.includes(st.file)) st.tabs.push(st.file);
  st.pos = st.pos || {};
  if (st.side === undefined) st.side = ideMobile() ? null : "explorer";
  if (!st.panel) st.panel = "results";
  if (st.panelOpen === undefined) st.panelOpen = !ideMobile();
}
function tabPatch() {
  const run = S.run, id = run.cur, inc = byId[id], st = run.inc[id];
  if (st.scratch == null) st.scratch = scratchTemplate(inc);
  ideState(st, inc);
  if (cm) { try { cm.swapDoc(new CodeMirror.Doc("")); } catch {} cm = null; }   // release docs held by an old editor
  const key = `${run.id}|${id}`; if (IDE.key !== key) { IDE.key = key; IDE.nav = []; IDE.fwd = []; }
  $("#tabbody").innerHTML = `<div class="ide${st.side ? " side-open" : ""}${st.panelOpen ? " panel-open" : ""}" id="ide">
    <div class="ide-top">
      <button class="ib" data-act="files" title="Explorer (Ctrl/Cmd-B)" aria-label="Explorer">${ideIcon("files")}</button>
      <button class="ib" data-act="search" title="Search all files (Ctrl/Cmd-Shift-F)" aria-label="Search all files">${ideIcon("search")}</button>
      <button class="ib" data-act="outline" title="Outline" aria-label="Outline">${ideIcon("outline")}</button>
      <span class="ide-sep"></span>
      <button class="ib" data-act="back" title="Go back (Alt-Left)" aria-label="Go back">${ideIcon("back")}</button>
      <button class="ib" data-act="fwd" title="Go forward (Alt-Right)" aria-label="Go forward">${ideIcon("fwd")}</button>
      <button class="ide-cmd" data-act="palette" title="Quick open (Ctrl/Cmd-P)"><span>${esc(id)}</span><kbd>${/Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent) ? "⌘" : "Ctrl+"}P</kbd></button>
      <button class="ib" data-act="def" title="Go to definition (F12, or Ctrl/Cmd-click)" aria-label="Go to definition">${ideIcon("def")}</button>
      <span class="ide-grow"></span>
      ${ideLocked(st) ? `<span class="ide-badge">Shipped: read only</span>` : ""}
      <button class="ide-run" id="run"${checksBusy.has(id) ? " disabled" : ""} title="Run the visible tests (Ctrl/Cmd-Enter)">${checksBusy.has(id) ? `<span class="busy"></span> Running` : `${ideIcon("run")} Run tests`}</button>
      <button class="ide-run alt" id="runscr" title="Run scratch.py in the terminal">${ideIcon("term")} Run scratch</button>
    </div>
    <div class="ide-body">
      <aside class="ide-side" id="ideside" aria-label="Sidebar"></aside>
      <div class="ide-scrim" data-act="closeside"></div>
      <main class="ide-main">
        <div class="ide-tabs" id="idetabs" role="tablist" aria-label="Open files"></div>
        <div class="ide-crumbs" id="idecrumbs"></div>
        ${coarse() && !ideRO(inc, st, st.file) ? `<div class="keybar" id="keybar">${KEYS.map(([l, v]) => `<button data-k="${esc(v)}" aria-label="${v === "tab" ? "Indent" : v === "untab" ? "Outdent" : v === "undo" ? "Undo" : v === "run" ? "Run" : "Insert " + esc(l)}">${esc(l)}</button>`).join("")}</div>` : ""}
        <div class="editor ide-editor" id="ed"></div>
        <section class="ide-panel" id="idepanel" aria-label="Panel">
          <div class="ide-ptabs" role="tablist">
            ${[["problems", "Problems"], ["results", "Test results"], ["terminal", "Terminal"]].map(([k, l]) => `<button role="tab" data-p="${k}" aria-selected="${st.panel === k}">${l}<span class="ide-count" id="pc-${k}"></span></button>`).join("")}
            <span class="ide-grow"></span><button class="ib sm" data-act="panel" aria-label="${st.panelOpen ? "Collapse panel" : "Expand panel"}" title="Toggle panel (Ctrl/Cmd-J)">${st.panelOpen ? "▾" : "▴"}</button>
          </div>
          <div class="ide-pbody" id="out" aria-live="polite"></div>
        </section>
      </main>
    </div>
    <div class="ide-status" id="idestatus"></div>
  </div>`;
  ideRenderSide(); ideRenderTabs(); ideRenderPanel();
  ideMountEditor();
  $$("#ide [data-act]").forEach(b => b.onclick = () => ideAct(b.dataset.act));
  $$("#ide [data-p]").forEach(b => b.onclick = () => { st.panel = b.dataset.p; st.panelOpen = true; saveRun(); $("#ide").classList.add("panel-open"); ideRenderPanel(); });
  $("#run").onclick = () => runChecks(true);
  $("#runscr").onclick = () => runScratch();
  ideBindKeys();
  const kb = $("#keybar");
  if (kb) $$("button", kb).forEach(b => {
    b.addEventListener("pointerdown", e => e.preventDefault());
    b.onclick = () => {
      const k = b.dataset.k;
      if (k === "run") { st.file === FILE_SCRATCH ? runScratch() : runChecks(true); return; }
      if (cm) {
        if (k === "tab") cm.somethingSelected() ? cm.indentSelection("add") : cm.replaceSelection("    ");
        else if (k === "untab") cm.indentSelection("subtract");
        else if (k === "undo") cm.undo();
        else cm.replaceSelection(k);
        cm.focus();
      } else {
        const t = $("#fb"); if (!t) return;
        if (k === "undo") { document.execCommand && document.execCommand("undo"); return; }
        if (k === "untab") { const s = t.selectionStart, ls = t.value.lastIndexOf("\n", s - 1) + 1; if (t.value.slice(ls, ls + 4) === "    ") t.setRangeText("", ls, ls + 4, "end"); }
        else t.setRangeText(k === "tab" ? "    " : k, t.selectionStart, t.selectionEnd, "end");
        t.focus(); t.dispatchEvent(new Event("input"));
      }
    };
  });
  dockKeybar();
}
function ideCtx() { const run = S.run; if (!run || !run.cur) return null; const id = run.cur; return { run, id, inc: byId[id], st: run.inc[id] }; }
function ideRenderSide() {
  const c = ideCtx(), el = $("#ideside"); if (!c || !el) return;
  const { inc, st, id } = c, mods = modified(id);
  $$("#ide .ide-top [data-act]").forEach(b => b.classList.toggle("on", b.dataset.act === (st.side === "explorer" ? "files" : st.side)));
  if (!st.side) { el.innerHTML = ""; return; }
  const item = (f, sub) => `<button class="ide-item${f === st.file ? " cur" : ""}${mods.includes(f) ? " mod" : ""}" data-f="${esc(f)}" title="${esc(ideLabel(f))}${ideRO(inc, st, f) ? " (read only)" : ""}"><span class="ide-fi">py</span><span class="ide-fn">${esc(ideLabel(f))}</span>${sub ? `<span class="ide-sub">${sub}</span>` : ""}</button>`;
  if (st.side === "explorer") {
    const own = Object.keys(inc.files).filter(f => isOwned(inc, f)), plat = Object.keys(inc.files).filter(f => !isOwned(inc, f));
    const open = st.tree || (st.tree = { svc: true, plat: true, tests: true });
    const group = (k, label, files, note) => `<div class="ide-grp"><button class="ide-gh" data-g="${k}" aria-expanded="${!!open[k]}"><span class="ide-car">${open[k] ? "▾" : "▸"}</span>${label}${note ? `<span class="ide-sub">${note}</span>` : ""}</button>${open[k] ? files.map(f => item(f, ideRO(inc, st, f) && f !== FILE_TESTS ? "read only" : "")).join("") : ""}</div>`;
    el.innerHTML = `<div class="ide-sh">Explorer<span class="ide-grow"></span><button class="ib sm" data-act="closeside" aria-label="Close sidebar">${ideIcon("close")}</button></div>
      ${group("svc", inc.repo ? "learnbot-api" : "service", own, "yours")}${plat.length ? group("plat", "platform", plat, "read only") : ""}${group("tests", "tests", [FILE_TESTS, FILE_SCRATCH])}
      <p class="ide-hint">Ctrl/Cmd-P opens any file. Type @ for symbols in this file, # for every symbol. F12 or Ctrl/Cmd-click jumps to a definition.</p>`;
    $$("[data-g]", el).forEach(b => b.onclick = () => { open[b.dataset.g] = !open[b.dataset.g]; ideRenderSide(); });
  } else if (st.side === "search") {
    const q = st.sq || "", hits = ideSearch(inc, st, q, { word: st.sw, cs: st.sc });
    const byFile = {}; hits.forEach(h => (byFile[h.file] = byFile[h.file] || []).push(h));
    el.innerHTML = `<div class="ide-sh">Search<span class="ide-grow"></span><button class="ib sm" data-act="closeside" aria-label="Close sidebar">${ideIcon("close")}</button></div>
      <div class="ide-sq"><input id="idesq" placeholder="Search all files" value="${esc(q)}" aria-label="Search all files" spellcheck="false" autocapitalize="off" autocorrect="off"><button class="ib sm${st.sc ? " on" : ""}" data-opt="sc" title="Match case" aria-pressed="${!!st.sc}">Aa</button><button class="ib sm${st.sw ? " on" : ""}" data-opt="sw" title="Whole word" aria-pressed="${!!st.sw}">ab</button></div>
      <div class="ide-sr" id="idesr">${q ? `<p class="ide-hint">${hits.length}${hits.length === 300 ? "+" : ""} result${hits.length === 1 ? "" : "s"} in ${Object.keys(byFile).length} file${Object.keys(byFile).length === 1 ? "" : "s"}</p>` : ""}${Object.entries(byFile).map(([f, hs]) => `<div class="ide-rf">${esc(ideLabel(f))}<span class="ide-sub">${hs.length}</span></div>${hs.map(h => `<button class="ide-hit" data-f="${esc(f)}" data-l="${h.line}" data-c="${h.ch}" data-n="${h.len}"><span class="ide-ln">${h.line + 1}</span><span class="mono">${esc(h.text.slice(Math.max(0, h.ch - 24), h.ch))}<mark>${esc(h.text.substr(h.ch, h.len))}</mark>${esc(h.text.slice(h.ch + h.len, h.ch + h.len + 60))}</span></button>`).join("")}`).join("")}</div>`;
    const inp = $("#idesq");
    inp.oninput = () => { st.sq = inp.value; clearTimeout(IDE.sqT); IDE.sqT = setTimeout(() => { const pos = inp.selectionStart; ideRenderSide(); const n = $("#idesq"); if (n) { n.focus(); n.setSelectionRange(pos, pos); } }, 160); };
    inp.onkeydown = e => { if (e.key === "Enter") { const h = $(".ide-hit", el); if (h) h.click(); } };
    $$("[data-opt]", el).forEach(b => b.onclick = () => { st[b.dataset.opt] = !st[b.dataset.opt]; ideRenderSide(); });
    $$(".ide-hit", el).forEach(b => b.onclick = () => ideOpen(b.dataset.f, { line: +b.dataset.l, ch: +b.dataset.c, len: +b.dataset.n }));
  } else if (st.side === "outline") {
    const syms = ideSymbols(inc, st).filter(s => s.file === st.file && s.kind !== "variable");
    el.innerHTML = `<div class="ide-sh">Outline<span class="ide-sub">${esc(ideLabel(st.file))}</span><span class="ide-grow"></span><button class="ib sm" data-act="closeside" aria-label="Close sidebar">${ideIcon("close")}</button></div>
      ${syms.length ? syms.map(s => `<button class="ide-hit" style="padding-left:${12 + Math.min(s.indent, 8) * 3}px" data-f="${esc(s.file)}" data-l="${s.line}" data-c="${s.ch}"><span class="ide-kind k-${s.kind}">${s.kind === "class" ? "C" : s.kind === "method" ? "m" : "ƒ"}</span><span class="mono">${esc(s.name)}</span><span class="ide-ln">${s.line + 1}</span></button>`).join("") : `<p class="ide-hint">No functions or classes in this file.</p>`}`;
    $$(".ide-hit", el).forEach(b => b.onclick = () => ideOpen(b.dataset.f, { line: +b.dataset.l, ch: +b.dataset.c }));
  }
  $$("[data-act]", el).forEach(b => b.onclick = () => ideAct(b.dataset.act));
  $$(".ide-item", el).forEach(b => b.onclick = () => ideOpen(b.dataset.f));
}
function ideRenderTabs() {
  const c = ideCtx(), el = $("#idetabs"); if (!c || !el) return;
  const { inc, st, id } = c, mods = modified(id);
  el.innerHTML = st.tabs.map(f => `<div class="ide-tab${f === st.file ? " cur" : ""}${mods.includes(f) ? " mod" : ""}" role="tab" aria-selected="${f === st.file}" tabindex="${f === st.file ? 0 : -1}" data-f="${esc(f)}" title="${esc(ideLabel(f))}${ideRO(inc, st, f) ? " (read only)" : ""}"><span class="ide-fn">${esc(ideLabel(f))}</span>${ideRO(inc, st, f) ? `<span class="ide-lock" aria-label="read only">ro</span>` : ""}<button class="ide-x" data-x="${esc(f)}" aria-label="Close ${esc(ideLabel(f))}">${mods.includes(f) ? "●" : "×"}</button></div>`).join("");
  $$(".ide-tab", el).forEach(t => {
    t.onclick = e => { if (e.target.closest(".ide-x")) return; ideOpen(t.dataset.f); };
    t.onauxclick = e => { if (e.button === 1) ideClose(t.dataset.f); };
    t.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ideOpen(t.dataset.f); } };
  });
  $$(".ide-x", el).forEach(b => b.onclick = e => { e.stopPropagation(); ideClose(b.dataset.x); });
  const cur = $(".ide-tab.cur", el); if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest", inline: "nearest" });
}
function ideRenderCrumbs(line) {
  const c = ideCtx(), el = $("#idecrumbs"); if (!c || !el) return;
  const { inc, st, id } = c;
  const parts = [inc.repo ? "learnbot-api" : isOwned(inc, st.file) && st.file !== FILE_TESTS && st.file !== FILE_SCRATCH ? "service" : st.file === FILE_TESTS || st.file === FILE_SCRATCH ? "tests" : "platform", ideLabel(st.file), ...ideCrumbs(inc, st, st.file, line || 0)];
  el.innerHTML = parts.map((p, i) => `<span${i === parts.length - 1 ? ' class="last"' : ""}>${esc(p)}</span>`).join(`<span class="ide-csep">›</span>`) + (ideRO(inc, st, st.file) ? `<span class="ide-badge">${st.file === FILE_TESTS ? "tests: read only" : ideLocked(st) ? "shipped: read only" : "platform: read only"}</span>` : "");
}
function ideRenderStatus(pos) {
  const c = ideCtx(), el = $("#idestatus"); if (!c || !el) return;
  const { inc, st } = c, lo = st.lastOut;
  const pass = lo && lo.results ? `${lo.results.filter(r => r.pass).length}/${lo.results.length} tests pass` : lo && lo.error ? "tests: error" : "tests not run";
  const probs = ideProblems(inc, st);
  el.innerHTML = `<button class="ide-sb" data-p="problems">⊘ ${probs.filter(p => p.sev === "err").length} ⚠ ${probs.filter(p => p.sev === "warn").length}</button><button class="ide-sb" data-p="results">${esc(pass)}</button><span class="ide-sb">scratch runs ${(st.investigation || []).length}</span><span class="ide-grow"></span><span class="ide-sb">Ln ${(pos?.line ?? 0) + 1}, Col ${(pos?.ch ?? 0) + 1}</span><span class="ide-sb">Spaces: 4</span><span class="ide-sb">Python 3.12 · standard library</span>`;
  $$("[data-p]", el).forEach(b => b.onclick = () => { st.panel = b.dataset.p; st.panelOpen = true; $("#ide")?.classList.add("panel-open"); ideRenderPanel(); });
}
function ideRenderPanel() {
  const c = ideCtx(), el = $("#out"); if (!c || !el) return;
  const { inc, st, id } = c;
  $$("#idepanel [data-p]").forEach(b => b.setAttribute("aria-selected", b.dataset.p === st.panel));
  const tog = $('#idepanel [data-act="panel"]'); if (tog) { tog.textContent = st.panelOpen ? "▾" : "▴"; tog.setAttribute("aria-label", st.panelOpen ? "Collapse panel" : "Expand panel"); }
  const probs = ideProblems(inc, st);
  const pc = $("#pc-problems"); if (pc) pc.textContent = probs.length ? probs.length : "";
  const lo = st.lastOut, pr = $("#pc-results"); if (pr) pr.textContent = lo && lo.results ? `${lo.results.filter(r => r.pass).length}/${lo.results.length}` : "";
  if (st.panel === "problems") {
    el.innerHTML = probs.length ? probs.map((p, i) => `<button class="ide-prob ${p.sev}" data-i="${i}"><span class="ide-sev">${p.sev === "err" ? "⊘" : "⚠"}</span><span>${esc(p.text)}</span>${p.file ? `<span class="ide-sub">${esc(ideLabel(p.file))}${p.line != null ? ":" + (p.line + 1) : ""}</span>` : ""}</button>`).join("") : `<p class="ide-hint">${lo ? "No problems found in the last run." : "Run the tests (Ctrl/Cmd-Enter) to see failures here, with links to the line."}</p>`;
    $$(".ide-prob", el).forEach(b => b.onclick = () => { const p = probs[+b.dataset.i]; if (p.file) ideOpen(p.file, p.line != null ? { line: p.line, ch: 0 } : null); });
  } else if (st.panel === "results") {
    el.innerHTML = checksBusy.has(id) ? `<p class="small muted"><span class="busy"></span> ${Py.state === "ready" ? "Running the visible tests…" : "Loading Python (first run takes a little longer)…"}</p>` : lo ? resultsHTML(lo) : `<p class="ide-hint">Run tests (Ctrl/Cmd-Enter) executes the visible tests against your code. Hidden tests run when you ship.</p>`;
  } else {
    const hist = (st.term || []).slice(-12);
    el.innerHTML = `<div class="ide-term" id="ideterm">${hist.length ? "" : `<div class="tdim">Python 3.12 terminal. Run scratch.py with the button above, or type one line of Python below (it runs against this service's code; import what you need).</div>`}${hist.map(h => `<div class="tcmd">$ ${esc(h.cmd)}</div><pre class="${h.err ? "terr" : ""}">${esc(h.err || h.out || "(no output: use print())")}</pre>`).join("")}${IDE.termBusy ? `<div class="tdim"><span class="busy"></span> running…</div>` : ""}</div>
      <div class="ide-prompt"><span>&gt;&gt;&gt;</span><input id="ideline" placeholder="import retriever; print(retriever.MIN_SCORE)" aria-label="Run one line of Python" spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off"></div>`;
    const t = $("#ideterm"); if (t) t.scrollTop = t.scrollHeight;
    const inp = $("#ideline");
    inp.onkeydown = e => {
      if (e.key === "Enter" && inp.value.trim()) { const code = inp.value.replace(/;\s*/g, "\n"); IDE.hist = [...(IDE.hist || []), inp.value].slice(-30); IDE.hi = IDE.hist.length; runScratch(code, inp.value); }
      if (e.key === "ArrowUp" && IDE.hist?.length) { IDE.hi = Math.max(0, (IDE.hi ?? IDE.hist.length) - 1); inp.value = IDE.hist[IDE.hi]; e.preventDefault(); }
      if (e.key === "ArrowDown" && IDE.hist?.length) { IDE.hi = Math.min(IDE.hist.length, (IDE.hi ?? 0) + 1); inp.value = IDE.hist[IDE.hi] || ""; e.preventDefault(); }
    };
  }
  ideRenderStatus(cm ? cm.getCursor() : st.pos?.[st.file]);
}
function ideDoc(inc, st, f) {
  const k = `${IDE.key}|${f}`, text = ideText(inc, st, f);
  let d = IDE.docs.get(k);
  if (!d || (d.getValue() !== text && normCode(d.getValue()) !== normCode(text))) { d = new CodeMirror.Doc(text, "python"); IDE.docs.set(k, d); }
  return d;
}
function ideMountEditor() {
  const c = ideCtx(); if (!c) return; const { inc, st } = c;
  const ed = $("#ed"), f = st.file, ro = ideRO(inc, st, f);
  ideRenderCrumbs(st.pos?.[f]?.line || 0);
  if (window.CodeMirror) {
    if (!cm) {
      cm = CodeMirror(ed, { value: "", mode: "python", lineNumbers: true, indentUnit: 4, tabSize: 4, matchBrackets: true, autoCloseBrackets: true, styleActiveLine: true, foldGutter: !!CodeMirror.fold, gutters: CodeMirror.fold ? ["CodeMirror-linenumbers", "CodeMirror-foldgutter"] : ["CodeMirror-linenumbers"],
        lineWrapping: false, viewportMargin: 20, inputStyle: coarse() ? "textarea" : "contenteditable", spellcheck: false, autocorrect: false, autocapitalize: false,
        extraKeys: {
          Tab: x => x.somethingSelected() ? x.indentSelection("add") : x.replaceSelection("    "), "Shift-Tab": x => x.indentSelection("subtract"),
          "Cmd-Enter": () => ideRun(), "Ctrl-Enter": () => ideRun(), F12: () => ideGoToDef(), "Shift-F12": () => ideRefs(),
          "Cmd-/": x => x.toggleComment && x.toggleComment(), "Ctrl-/": x => x.toggleComment && x.toggleComment(),
          "Ctrl-G": "jumpToLine", "Cmd-G": "jumpToLine", "Ctrl-Space": () => ideComplete(), "Alt-Left": () => ideBack(), "Alt-Right": () => ideFwd(),
        } });
      cm.on("change", (x, ch) => {
        const cc = ideCtx(); if (!cc) return; const f2 = cc.st.file; if (ideRO(cc.inc, cc.st, f2)) return;
        if (ch.origin === "paste" && ch.text.join("\n").length > 120) cc.st.pastes++;
        const v = x.getValue(); if (f2 === FILE_SCRATCH) cc.st.scratch = v; else cc.st.files[f2] = v;
        saveRun(); ideMarkMod();
        clearTimeout(IDE.crT); IDE.crT = setTimeout(() => { if (cm) ideRenderCrumbs(cm.getCursor().line); }, 250);
      });
      cm.on("cursorActivity", x => { const cc = ideCtx(); if (!cc) return; const p = x.getCursor(); cc.st.pos[cc.st.file] = { line: p.line, ch: p.ch }; clearTimeout(IDE.cuT); IDE.cuT = setTimeout(() => { ideRenderCrumbs(p.line); ideRenderStatus(p); }, 120); });
      cm.getWrapperElement().addEventListener("mousedown", e => {
        if (!(e.metaKey || e.ctrlKey)) return;
        const p = cm.coordsChar({ left: e.clientX, top: e.clientY }); e.preventDefault();
        setTimeout(() => { cm.setCursor(p); ideGoToDef(); }, 0);
      });
    }
    cm.swapDoc(ideDoc(inc, st, f));
    cm.setOption("readOnly", ro);
    const p = st.pos?.[f]; if (p) { cm.setCursor(p); setTimeout(() => cm && cm.scrollIntoView(p, 120), 0); }
    setTimeout(() => cm && cm.refresh(), 30);
  } else {
    ed.innerHTML = `<textarea class="fallback" id="fb" spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off" aria-label="Code editor: ${esc(ideLabel(f))}" ${ro ? "readonly" : ""}>${esc(ideText(inc, st, f))}</textarea>`;
    const t = $("#fb");
    t.addEventListener("keydown", e => { if (e.key === "Tab") { e.preventDefault(); t.setRangeText("    ", t.selectionStart, t.selectionEnd, "end"); t.dispatchEvent(new Event("input")); } if ((e.metaKey || e.ctrlKey) && e.key === "Enter") ideRun(); });
    t.addEventListener("paste", e => { if ((e.clipboardData?.getData("text") || "").length > 120) st.pastes++; });
    t.oninput = () => { if (ro) return; if (f === FILE_SCRATCH) st.scratch = t.value; else st.files[f] = t.value; saveRun(); ideMarkMod(); };
  }
  ideRenderStatus(st.pos?.[f]);
}
function ideMarkMod() {
  const c = ideCtx(); if (!c) return; const mods = modified(c.id);
  $$("#idetabs .ide-tab").forEach(t => { const m = mods.includes(t.dataset.f); t.classList.toggle("mod", m); const x = $(".ide-x", t); if (x) x.textContent = m ? "●" : "×"; });
  $$("#ideside .ide-item").forEach(t => t.classList.toggle("mod", mods.includes(t.dataset.f)));
}
function ideOpen(f, pos, { push = true } = {}) {
  const c = ideCtx(); if (!c) return; const { st, inc } = c;
  if (!ideAllFiles(inc).includes(f)) return;
  if (push) { const cur = cm ? cm.getCursor() : st.pos?.[st.file] || { line: 0, ch: 0 }; IDE.nav.push({ file: st.file, line: cur.line, ch: cur.ch }); if (IDE.nav.length > 50) IDE.nav.shift(); IDE.fwd = []; }
  if (cm) { const p = cm.getCursor(); st.pos[st.file] = { line: p.line, ch: p.ch }; }
  st.file = f; if (!st.tabs.includes(f)) st.tabs.push(f);
  if (pos) st.pos[f] = { line: pos.line, ch: pos.ch || 0 };
  if (ideMobile() && st.side) { st.side = null; $("#ide")?.classList.remove("side-open"); }
  saveRun();
  const hadKeybar = !!$("#keybar"), needKeybar = coarse() && !ideRO(inc, st, f);
  if (hadKeybar !== needKeybar) { tabPatch(); ideFlash(pos); return; }
  ideRenderTabs(); ideRenderSide(); ideMountEditor(); ideFlash(pos);
}
function ideFlash(pos) {
  if (!cm || !pos) return;
  const from = { line: pos.line, ch: pos.ch || 0 }, to = pos.len ? { line: pos.line, ch: (pos.ch || 0) + pos.len } : null;
  setTimeout(() => {
    if (!cm) return;
    to ? cm.setSelection(from, to) : cm.setCursor(from);
    const h = cm.getScrollInfo().clientHeight; cm.scrollIntoView(from, Math.max(60, h / 3));
    const ln = cm.addLineClass(from.line, "background", "ide-flash"); setTimeout(() => cm && cm.removeLineClass(ln, "background", "ide-flash"), 900);
    if (!ideMobile()) cm.focus();
  }, 40);
}
function ideClose(f) {
  const c = ideCtx(); if (!c) return; const { st } = c;
  const i = st.tabs.indexOf(f); if (i < 0) return;
  if (st.tabs.length === 1) { toast("At least one file stays open."); return; }
  st.tabs.splice(i, 1);
  if (st.file === f) { ideOpen(st.tabs[Math.max(0, i - 1)], null, { push: false }); return; }
  saveRun(); ideRenderTabs();
}
function ideWordAt() {
  if (!cm) return {};
  const p = cm.getCursor(), line = cm.getLine(p.line) || "";
  let s = p.ch, e = p.ch;
  while (s > 0 && /\w/.test(line[s - 1])) s--;
  while (e < line.length && /\w/.test(line[e])) e++;
  const word = line.slice(s, e);
  const qm = line.slice(0, s).match(/(\w+)\.$/);
  return { word, qual: qm ? qm[1] : null, line: p.line };
}
function ideGoToDef() {
  const c = ideCtx(); if (!c) return; const { inc, st } = c;
  const { word, qual, line } = ideWordAt();
  if (!word) { toast("Put the cursor on a name first."); return; }
  const d = ideDefinition(inc, st, word, qual, st.file, line);
  if (!d) { toast(`No definition of ${word} in this service. It may be from the standard library.`); return; }
  if (d.file === st.file && d.line === line) { ideRefs(word); return; }   // already at the definition: show uses instead
  ideOpen(d.file, { line: d.line, ch: d.ch || 0, len: d.name ? 0 : 0 });
}
function ideRefs(w) {
  const c = ideCtx(); if (!c) return; const { st } = c;
  const word = w || ideWordAt().word; if (!word) return;
  st.side = "search"; st.sq = word; st.sw = true; st.sc = true; saveRun();
  $("#ide")?.classList.add("side-open"); ideRenderSide();
}
function ideBack() { const c = ideCtx(); if (!c || !IDE.nav.length) return; const cur = cm ? cm.getCursor() : { line: 0, ch: 0 }; IDE.fwd.push({ file: c.st.file, line: cur.line, ch: cur.ch }); const p = IDE.nav.pop(); ideOpen(p.file, p, { push: false }); }
function ideFwd() { const c = ideCtx(); if (!c || !IDE.fwd.length) return; const cur = cm ? cm.getCursor() : { line: 0, ch: 0 }; IDE.nav.push({ file: c.st.file, line: cur.line, ch: cur.ch }); const p = IDE.fwd.pop(); ideOpen(p.file, p, { push: false }); }
function ideRun() { const c = ideCtx(); if (!c) return; c.st.file === FILE_SCRATCH ? runScratch() : runChecks(true); }
function ideAct(a) {
  const c = ideCtx(); if (!c) return; const { st } = c; const ide = $("#ide");
  const side = v => { st.side = st.side === v ? null : v; saveRun(); ide.classList.toggle("side-open", !!st.side); ideRenderSide(); if (st.side === "search") setTimeout(() => { const i = $("#idesq"); if (i) { i.focus(); i.select(); } }, 20); };
  if (a === "files") side("explorer");
  else if (a === "search") side("search");
  else if (a === "outline") side("outline");
  else if (a === "closeside") { st.side = null; saveRun(); ide.classList.remove("side-open"); ideRenderSide(); }
  else if (a === "back") ideBack();
  else if (a === "fwd") ideFwd();
  else if (a === "def") ideGoToDef();
  else if (a === "palette") idePalette("");
  else if (a === "panel") { st.panelOpen = !st.panelOpen; saveRun(); ide.classList.toggle("panel-open", st.panelOpen); ideRenderPanel(); setTimeout(() => cm && cm.refresh(), 30); }
}
function idePalette(prefix) {
  const c = ideCtx(); if (!c) return; const { inc, st } = c;
  $(".ide-pal-back")?.remove();
  const back = document.createElement("div"); back.className = "ide-pal-back";
  back.innerHTML = `<div class="ide-pal" role="dialog" aria-modal="true" aria-label="Quick open"><input id="palin" value="${esc(prefix)}" placeholder="Go to file. Type @ for symbols in this file, # for all symbols, : for a line" spellcheck="false" autocapitalize="off" autocorrect="off" autocomplete="off" aria-label="Quick open"><div class="ide-pal-list" id="pallist" role="listbox"></div></div>`;
  document.body.append(back);
  const inp = $("#palin", back), list = $("#pallist", back); let items = [], sel = 0;
  const prev = document.activeElement;
  const close = () => { back.remove(); try { (cm && !ideMobile() ? cm : prev)?.focus(); } catch {} };
  const fuzzy = (q, s) => { q = q.toLowerCase(); s = s.toLowerCase(); let j = 0; for (const ch of s) if (ch === q[j]) j++; return j === q.length; };
  const draw = () => {
    const v = inp.value, syms = ideSymbols(inc, st);
    if (v.startsWith(":")) { const n = parseInt(v.slice(1)); items = n ? [{ label: `Go to line ${n}`, sub: ideLabel(st.file), go: () => ideOpen(st.file, { line: n - 1, ch: 0 }) }] : []; }
    else if (v.startsWith("@")) items = syms.filter(s => s.file === st.file && fuzzy(v.slice(1), s.name)).map(s => ({ label: s.name, kind: s.kind, sub: `${s.parent ? s.parent + " · " : ""}line ${s.line + 1}`, go: () => ideOpen(s.file, { line: s.line, ch: s.ch }) }));
    else if (v.startsWith("#")) items = syms.filter(s => s.kind !== "variable" || /^[A-Z_0-9]+$/.test(s.name)).filter(s => fuzzy(v.slice(1), s.name)).map(s => ({ label: s.name, kind: s.kind, sub: `${ideLabel(s.file)}:${s.line + 1}`, go: () => ideOpen(s.file, { line: s.line, ch: s.ch }) }));
    else items = ideAllFiles(inc).filter(f => fuzzy(v, ideLabel(f))).map(f => ({ label: ideLabel(f), sub: f === FILE_TESTS || f === FILE_SCRATCH ? "tests" : isOwned(inc, f) ? (inc.repo ? "learnbot-api" : "service") : "platform · read only", go: () => ideOpen(f) }));
    items = items.slice(0, 60); sel = Math.min(sel, Math.max(0, items.length - 1));
    list.innerHTML = items.length ? items.map((it, i) => `<button role="option" aria-selected="${i === sel}" data-i="${i}">${it.kind ? `<span class="ide-kind k-${it.kind}">${it.kind === "class" ? "C" : it.kind === "method" ? "m" : it.kind === "variable" ? "v" : "ƒ"}</span>` : `<span class="ide-fi">py</span>`}<span class="mono">${esc(it.label)}</span><span class="ide-sub">${esc(it.sub || "")}</span></button>`).join("") : `<p class="ide-hint">No matches.</p>`;
    $$("button", list).forEach(b => b.onclick = () => { const it = items[+b.dataset.i]; close(); it.go(); });
    const cur = $('[aria-selected="true"]', list); if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  };
  inp.oninput = () => { sel = 0; draw(); };
  inp.onkeydown = e => {
    if (e.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); draw(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); draw(); e.preventDefault(); }
    else if (e.key === "Enter") { const it = items[sel]; e.preventDefault(); close(); if (it) it.go(); }
    else if (e.key === "Escape") { e.preventDefault(); close(); }
  };
  back.addEventListener("mousedown", e => { if (e.target === back) close(); });
  draw(); setTimeout(() => { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }, 0);
}
function ideComplete() {
  if (!cm || !cm.showHint) return;
  const c = ideCtx(); if (!c) return; const { inc, st } = c;
  const KW = "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield print len range dict list set tuple str int float isinstance enumerate zip sorted min max sum any all".split(" ");
  cm.showHint({ completeSingle: false, hint: x => {
    const p = x.getCursor(), line = x.getLine(p.line); let s = p.ch; while (s > 0 && /\w/.test(line[s - 1])) s--;
    const w = line.slice(s, p.ch); const names = new Set([...ideSymbols(inc, st).map(y => y.name), ...KW, ...(x.getValue().match(/\b[A-Za-z_]\w{2,}\b/g) || [])]);
    const list = [...names].filter(n => n.startsWith(w) && n !== w).sort((a, b) => a.length - b.length || a.localeCompare(b)).slice(0, 40);
    return { list, from: CodeMirror.Pos(p.line, s), to: CodeMirror.Pos(p.line, p.ch) };
  } });
}
let ideKeysBound = false;
function ideBindKeys() {
  if (ideKeysBound) return; ideKeysBound = true;
  document.addEventListener("keydown", e => {
    if (!$("#ide") || $(".ide-pal-back") || document.querySelector("[role=dialog]:not(.ide-pal)")) return;
    const mod = e.metaKey || e.ctrlKey, k = e.key.toLowerCase();
    if (mod && !e.shiftKey && k === "p") { e.preventDefault(); idePalette(""); }
    else if (mod && e.shiftKey && k === "o") { e.preventDefault(); idePalette("@"); }
    else if (mod && e.shiftKey && k === "f") { e.preventDefault(); const c = ideCtx(); if (c) { const w = cm && cm.getSelection(); if (w && !w.includes("\n")) c.st.sq = w; c.st.side = "explorer"; } ideAct("search"); }
    else if (mod && e.shiftKey && k === "e") { e.preventDefault(); const c = ideCtx(); if (c) c.st.side = null; ideAct("files"); }
    else if (mod && !e.shiftKey && k === "b") { e.preventDefault(); const c = ideCtx(); if (c) ideAct(c.st.side ? "closeside" : "files"); }
    else if (mod && !e.shiftKey && k === "j") { e.preventDefault(); ideAct("panel"); }
    else if (mod && k === "enter" && !(e.target.closest && e.target.closest(".CodeMirror"))) { e.preventDefault(); ideRun(); }
    else if (e.altKey && e.key === "ArrowLeft" && !(e.target.closest && e.target.closest("input,textarea:not(.fallback)"))) { e.preventDefault(); ideBack(); }
    else if (e.altKey && e.key === "ArrowRight" && !(e.target.closest && e.target.closest("input,textarea:not(.fallback)"))) { e.preventDefault(); ideFwd(); }
  });
}
