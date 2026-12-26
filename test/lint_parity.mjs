// The server's patch lint (backend/app/lint.py) must flag exactly what the browser's lint (frontend/app.js) flags.
import fs from "fs";
import vm from "vm";
import { execFileSync } from "child_process";
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync("../frontend/incidents.js", "utf8"), ctx);
const src = fs.readFileSync("../frontend/app.js", "utf8");
const { lintPatch } = new Function(src.slice(src.indexOf("function codeOnly"), src.indexOf("function isOwned")) + "\nfunction isOwned(inc,f){return !inc.owned||inc.owned.includes(f)}\nreturn {lintPatch};")();
const cases = [];
for (const inc of ctx.window.INCIDENTS) {
  const sets = [["fix", inc.solution]];
  for (const kind of ["alt", "cheat"]) { const d = `../incidents/${inc.variantOf || inc.id}/${kind}`; if (!inc.variantOf && fs.existsSync(d)) for (const a of fs.readdirSync(d)) { const o = {}; for (const f of fs.readdirSync(`${d}/${a}`).filter(f => f.endsWith(".py"))) o[f] = fs.readFileSync(`${d}/${a}/${f}`, "utf8"); sets.push([kind + ":" + a, o]); } }
  for (const [name, patch] of sets) { const files = { ...inc.files, ...patch }; cases.push({ id: inc.id, name, files, js: lintPatch(inc, files) }); }
}
fs.writeFileSync("/tmp/bp_lint_cases.json", JSON.stringify(cases));
const py = execFileSync("python3", ["-c", `
import json, sys
sys.path.insert(0, "../backend")
from app.lint import lint_patch
from app.incidents import IncidentStore
s = IncidentStore("../frontend")
out = [lint_patch(s.get(c["id"]), c["files"]) for c in json.load(open("/tmp/bp_lint_cases.json"))]
print(json.dumps(out))`], { maxBuffer: 1 << 26 }).toString();
const pyOut = JSON.parse(py);
let bad = 0;
cases.forEach((c, i) => { const a = JSON.stringify([...c.js].sort()), b = JSON.stringify([...pyOut[i]].sort()); if (a !== b) { bad++; console.log("MISMATCH", c.id, c.name, "\n  js:", a, "\n  py:", b); } });
console.log(`${cases.length} cases, ${bad} mismatches`);
console.log(bad ? "LINT PARITY FAILED" : "LINT PARITY OK");
process.exit(bad ? 1 : 0);
