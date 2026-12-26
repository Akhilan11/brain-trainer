// The judge's canaries: an intact harness passes them; a harness that reports every test as passing,
// or reports no tampering, is caught.
import { loadPyodide } from "pyodide"; import fs from "fs"; import vm from "vm";
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync("../frontend/incidents.js", "utf8"), ctx);
const app = fs.readFileSync("../frontend/app.js", "utf8");
const J = new Function(app.slice(app.indexOf("function disguiseTests"), app.indexOf("function judgeRun")) + "\nreturn {disguiseTests, canarySrc, readCanaries};")();
const py = await loadPyodide(); py.runPython(ctx.window.HARNESS);
let bad = 0;
for (const inc of ctx.window.INCIDENTS) {
  const plat = Object.keys(inc.files).filter(f => !inc.owned.includes(f))[0]?.slice(0, -3) || null;
  const d = J.disguiseTests(inc.hidden, "qwert", "h");
  py.globals.set("_f", JSON.stringify({ ...inc.files, ...inc.solution })); py.globals.set("_t", d.src + J.canarySrc("qwert", "h", plat)); py.globals.set("_l", "test_hidden"); py.globals.set("_o", JSON.stringify(inc.owned));
  const raw = JSON.parse(await py.runPythonAsync("import json\njson.dumps(await run_tests(json.loads(_f), _t, _l, json.loads(_o)))"));
  const good = J.readCanaries(raw, "qwert", "h", d.map, plat);
  const forgedPass = J.readCanaries({ ...raw, results: raw.results.map(x => ({ ...x, pass: true })) }, "qwert", "h", d.map, plat);
  const forgedBlind = J.readCanaries({ ...raw, tamper: [] }, "qwert", "h", d.map, plat);
  const names = good.res.results.map(x => x.name).sort().join(",") === Object.values(d.map).sort().join(",");
  const allPass = good.res.results.every(x => x.pass) && !good.res.tamper.length;
  const ok = good.ok && !forgedPass.ok && (!plat || !forgedBlind.ok) && names && allPass;
  if (!ok) bad++;
  console.log(inc.id.padEnd(18), ok ? "ok" : "PROBLEM", JSON.stringify({ intact: good.ok, forgedPass: forgedPass.ok, forgedBlind: forgedBlind.ok, names, allPass }));
}
console.log(bad ? "PROBLEMS " + bad : "CANARIES OK");
