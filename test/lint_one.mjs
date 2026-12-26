// node lint_one.mjs <incident id> <patch dir>: prints the app's integrity lint flags for that patch as JSON
import fs from "fs"; import vm from "vm"; import path from "path";
const here = path.dirname(new URL(import.meta.url).pathname);
const ctx = { window: {} }; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(here + "/../frontend/incidents.js", "utf8"), ctx);
const src = fs.readFileSync(here + "/../frontend/app.js", "utf8");
const { lintPatch } = new Function(src.slice(src.indexOf("function codeOnly"), src.indexOf("function isOwned")) + "\nfunction isOwned(inc,f){return !inc.owned||inc.owned.includes(f)}\nreturn {lintPatch};")();
const [id, dir] = process.argv.slice(2);
const inc = ctx.window.INCIDENTS.find(x => x.id === id);
const patch = {}; for (const f of fs.readdirSync(dir)) patch[f] = fs.readFileSync(path.join(dir, f), "utf8");
console.log(JSON.stringify(lintPatch(inc, { ...inc.files, ...patch })));
