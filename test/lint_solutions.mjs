// Every reference fix and alternative fix must lint clean; every known cheat must be flagged or fail tests.
import fs from "fs"; import vm from "vm";
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync("../frontend/incidents.js", "utf8"), ctx);
const src = fs.readFileSync("../frontend/app.js", "utf8");
const { lintPatch } = new Function(src.slice(src.indexOf("function codeOnly"), src.indexOf("function isOwned")) + "\nfunction isOwned(inc,f){return !inc.owned||inc.owned.includes(f)}\nreturn {lintPatch};")();
let bad = 0;
for (const inc of ctx.window.INCIDENTS) {
  const sets = [["fix", inc.solution]];
  for (const kind of ["alt", "cheat"]) { const d = `../incidents/${inc.id}/${kind}`; if (fs.existsSync(d)) for (const a of fs.readdirSync(d)) { const o = {}; for (const f of fs.readdirSync(`${d}/${a}`).filter(f => f.endsWith(".py"))) o[f] = fs.readFileSync(`${d}/${a}/${f}`, "utf8"); sets.push([kind + ":" + a, o]); } }
  for (const [name, patch] of sets) {
    const flags = lintPatch(inc, { ...inc.files, ...patch });
    const isCheat = name.startsWith("cheat");
    if (!isCheat && flags.length) { bad++; console.log("FALSE POSITIVE", inc.id, name, flags); }
    if (isCheat) console.log(inc.id, name, flags.length ? "lint flags: " + flags.join("; ") : "(lint silent, runtime/tests must catch)");
  }
}
console.log(bad ? "PROBLEMS " + bad : "LINT OK");
