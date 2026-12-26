import { loadPyodide } from "pyodide";
import fs from "fs";
import vm from "vm";
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync("../site/incidents.js", "utf8"), ctx);
const INC = ctx.window.INCIDENTS, HARNESS = ctx.window.HARNESS;
const py = await loadPyodide();
py.runPython(HARNESS);
console.log("python", py.runPython("import sys; sys.version"));
let bad = 0;
for (const inc of INC) {
  const fixed = { ...inc.files, ...inc.solution };
  const out = [];
  for (const [label, files] of [["buggy", inc.files], ["fixed", fixed]]) {
    for (const t of ["tests", "hidden"]) {
      py.globals.set("_f", JSON.stringify(files)); py.globals.set("_t", inc[t]); py.globals.set("_l", t === "tests" ? "test_visible" : "test_hidden");
      const t0 = Date.now();
      const r = JSON.parse(await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l))"));
      const p = r.ok ? r.results.filter(x => x.pass).length : "ERR " + r.error;
      const n = r.ok ? r.results.length : 0;
      out.push(`${label}/${t}:${p}/${n} ${Date.now() - t0}ms`);
      if (label === "fixed" && p !== n) bad++;
      if (label === "fixed" && !r.ok) console.log(r);
    }
  }
  console.log(inc.id.padEnd(18), out.join("  "));
}
console.log(bad ? "PROBLEMS " + bad : "ALL FIXED PASS IN PYODIDE");
