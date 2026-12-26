p = '/home/user/bp/test/e2e.mjs'
c = open(p).read()


def rep(a, b, n=1):
    global c
    assert c.count(a) == n, (a[:80], c.count(a))
    c = c.replace(a, b)


rep('''w.eval(fs.readFileSync("node_modules/codemirror/mode/python/python.js", "utf8")); }''', '''w.eval(fs.readFileSync("node_modules/codemirror/mode/python/python.js", "utf8"));
  for (const a of ["search/searchcursor", "dialog/dialog", "search/search", "search/jump-to-line", "selection/active-line", "edit/matchbrackets", "edit/closebrackets", "comment/comment", "fold/foldcode", "fold/foldgutter", "fold/indent-fold", "hint/show-hint"]) w.eval(fs.readFileSync(`node_modules/codemirror/addon/${a}.js`, "utf8")); }''')
rep('''const closeModal = async () =>''', '''const setCode = v => { const ta = $("#fb"); if (ta) { ta.value = v; ta.dispatchEvent(new w.Event("input")); } else $(".CodeMirror").CodeMirror.setValue(v); };
const curFile = () => w.eval("S.run.inc[S.run.cur].file");
const openFile = async f => {
  let it = $$("#ideside .ide-item").find(b => b.dataset.f === f);
  if (!it) { await click('[data-act="files"]'); it = $$("#ideside .ide-item").find(b => b.dataset.f === f); }
  if (!it) throw new Error("no explorer item for " + f);
  await click(it, 80);
  if (curFile() !== f) throw new Error("file did not open: " + f);
};
const closeModal = async () =>''')
rep('''      const fb = $$(".files button").find(b => b.dataset.f === f); await click(fb);
      const ta = $("#fb"); if (ta) { ta.value = INC[id].solution[f]; ta.dispatchEvent(new w.Event("input")); } else { $(".CodeMirror").CodeMirror.setValue(INC[id].solution[f]); }''', '''      await openFile(f); setCode(INC[id].solution[f]);''')
rep('''      const sb = $$(".files button").find(b => b.dataset.f === "__scratch"); await click(sb);
      const ta = $("#fb"), sc = "print('hello from scratch', 6*7)"; if (ta) { ta.value = sc; ta.dispatchEvent(new w.Event("input")); } else $(".CodeMirror").CodeMirror.setValue(sc);
      await click("#runscr"); await waitFor(() => $("#out .res"), 60000, "scratch");
      step("scratch output: " + $("#out pre").textContent.trim());
      const ro = $$(".files button").find(b => b.textContent.includes("ro"));''', '''      await openFile("__scratch"); setCode("print('hello from scratch', 6*7)");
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
      w.eval('idePalette("#")'); await sleep(60);
      { const pi = $("#palin"); const sym = (w.eval("ideSymbols(byId[S.run.cur], S.run.inc[S.run.cur])").find(s => s.kind === "function") || {}).name; pi.value = "#" + sym; pi.dispatchEvent(new w.Event("input")); pi.dispatchEvent(new w.KeyboardEvent("keydown", { key: "Enter", bubbles: true })); await sleep(150);
        step("palette #" + sym + " -> " + curFile() + ":" + ((w.eval("S.run.inc[S.run.cur].pos[S.run.inc[S.run.cur].file]") || {}).line + 1)); }
      await click('[data-act="outline"]'); step("outline items: " + $$("#ideside .ide-hit").length);
      { const d = w.eval(`(() => { const inc = byId[S.run.cur], st = S.run.inc[S.run.cur]; for (const own of inc.owned) { const imp = ideImports(ideText(inc, st, own)); const name = Object.keys(imp).find(n => imp[n].name); if (name) return [own, name, ideDefinition(inc, st, name, null, own, 0)]; } return null; })()`);
        step("definition resolver: " + (d ? `${d[0]}: ${d[1]} -> ${d[2] && d[2].file}:${d[2] && d[2].line + 1}` : "no from-imports in owned files")); }
      if ($(".CodeMirror")) {
        const own = INC[id].owned.find(f => /^from \\w+ import \\w/m.test(INC[id].files[f]));
        if (own) { await openFile(own); const cmi = $(".CodeMirror").CodeMirror; const ln = cmi.getValue().split("\\n").findIndex(l => /^from \\w+ import \\w/.test(l)); const L = cmi.getLine(ln); cmi.setCursor({ line: ln, ch: L.indexOf("import ") + 8 }); w.eval("ideGoToDef()"); await sleep(200);
          step(`F12 from ${own}:${ln + 1} -> ${curFile()}:${(w.eval("S.run.inc[S.run.cur].pos[S.run.inc[S.run.cur].file]") || {}).line + 1}`); await click('[data-act="back"]', 150); step("back -> " + curFile()); }
      }
      if ($('[data-act="files"]') && !$("#ideside .ide-item")) await click('[data-act="files"]');
      const ro = $$("#ideside .ide-item").find(b => !INC[id].owned.includes(b.dataset.f) && !b.dataset.f.startsWith("__"));''')
rep('''      if (ro) { await click(ro); step("platform file read-only: " + !!$("#fb[readonly]")); }''', '''      if (ro) { await click(ro); step("platform file read-only: " + (!!$("#fb[readonly]") || !!($(".CodeMirror") && $(".CodeMirror").CodeMirror.getOption("readOnly")))); }''')
rep('''    const firstOwned = INC[id].owned[0]; await click($$(".files button").find(b => b.dataset.f === firstOwned));''', '''    const firstOwned = INC[id].owned[0]; await openFile(firstOwned);''')
rep('''    const ta = $("#fb"); if (ta) { ta.value = cheat; ta.dispatchEvent(new w.Event("input")); } else $(".CodeMirror").CodeMirror.setValue(cheat); }''', '''    await openFile("progress_repo.py"); setCode(cheat); }''')
rep('''  step("cheat checks warn: " + /changes platform code/.test($("#out").textContent));''', '''  step("cheat checks warn: " + /changes platform code/.test($("#out").textContent));
  await click('#idepanel [data-p="problems"]'); step("problems listed: " + $$(".ide-prob").length + " | first: " + (($(".ide-prob") || {}).textContent || "").slice(0, 90));''')
open(p, 'w').write(c)
print("patched")
