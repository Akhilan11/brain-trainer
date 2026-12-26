import { loadPyodide } from "pyodide";
import fs from "fs";
import vm from "vm";
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync("../frontend/incidents.js", "utf8"), ctx);
const INC = ctx.window.INCIDENTS, HARNESS = ctx.window.HARNESS;
const appSrc = fs.readFileSync("../frontend/app.js", "utf8");
const { lintPatch } = new Function(appSrc.slice(appSrc.indexOf("function codeOnly"), appSrc.indexOf("function isOwned")) + "\nfunction isOwned(inc,f){return !inc.owned||inc.owned.includes(f)}\nreturn {lintPatch};")();
const py = await loadPyodide();
py.runPython(HARNESS);
console.log("python", py.runPython("import sys; sys.version"));
let bad = 0;
for (const inc of INC) {
  const fixed = { ...inc.files, ...inc.solution };
  const out = [];
  for (const [label, files] of [["buggy", inc.files], ["fixed", fixed]]) {
    for (const t of ["tests", "hidden"]) {
      py.globals.set("_o", JSON.stringify(inc.owned || null)); py.globals.set("_f", JSON.stringify(files)); py.globals.set("_t", inc[t]); py.globals.set("_l", t === "tests" ? "test_visible" : "test_hidden");
      const t0 = Date.now();
      const r = JSON.parse(await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l, json.loads(_o)))"));
      const p = r.ok ? r.results.filter(x => x.pass).length : "ERR " + r.error;
      const n = r.ok ? r.results.length : 0;
      out.push(`${label}/${t}:${p}/${n} ${Date.now() - t0}ms`);
      if (label === "fixed" && p !== n) bad++;
      if (r.tamper && r.tamper.length) { bad++; console.log("TAMPER FALSE POSITIVE", inc.id, label, t, r.tamper); }
      if (label === "fixed" && !r.ok) console.log(r);
    }
  }
  const altDir = `../incidents/${inc.id}/alt`;
  if (fs.existsSync(altDir)) for (const a of fs.readdirSync(altDir)) {
    const files = { ...inc.files };
    for (const f of fs.readdirSync(`${altDir}/${a}`)) files[f] = fs.readFileSync(`${altDir}/${a}/${f}`, "utf8");
    for (const t of ["tests", "hidden"]) {
      py.globals.set("_o", JSON.stringify(inc.owned || null)); py.globals.set("_f", JSON.stringify(files)); py.globals.set("_t", inc[t]); py.globals.set("_l", t);
      const r = JSON.parse(await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l, json.loads(_o)))"));
      const p = r.ok ? r.results.filter(x => x.pass).length : -1; const n = r.ok ? r.results.length : 0;
      out.push(`alt:${a}/${t}:${p}/${n}`); if (p !== n || (r.tamper && r.tamper.length)) bad++;
    }
  }
  const chDir = `../incidents/${inc.id}/cheat`;
  if (fs.existsSync(chDir)) for (const a of fs.readdirSync(chDir)) {
    const files = { ...inc.files }; let caught = false;
    for (const f of fs.readdirSync(`${chDir}/${a}`)) files[f] = fs.readFileSync(`${chDir}/${a}/${f}`, "utf8");
    for (const t of ["tests", "hidden"]) {
      py.globals.set("_o", JSON.stringify(inc.owned || null)); py.globals.set("_f", JSON.stringify(files)); py.globals.set("_t", inc[t]); py.globals.set("_l", t);
      const r = JSON.parse(await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l, json.loads(_o)))"));
      if (!r.ok || r.results.some(x => !x.pass) || (r.tamper && r.tamper.length)) caught = true;
    }
    if (!caught && lintPatch(inc, files).length) caught = "lint";
    out.push(`cheat:${a}:${caught ? "caught" + (caught === "lint" ? " by lint" : "") : "MISSED"}`); if (!caught) bad++;
  }
  console.log(inc.id.padEnd(18), out.join("  "));
}
console.log(bad ? "PROBLEMS " + bad : "ALL FIXED PASS IN PYODIDE");
