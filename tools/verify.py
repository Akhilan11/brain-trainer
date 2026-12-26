import sys, os, json, asyncio, glob, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from harness import run_tests
from meta import META

def load(d):
    files = {os.path.basename(p): open(p).read() for p in glob.glob(f"{d}/src/*.py")}
    fixed = dict(files); fixed.update({os.path.basename(p): open(p).read() for p in glob.glob(f"{d}/fix/*.py")})
    return files, fixed

async def check(d):
    files, fixed = load(d)
    owned = META[os.path.basename(d.rstrip('/'))].get('owned')
    ok = True
    for label, fs in (("buggy", files), ("fixed", fixed)):
        for t in ("test_visible", "test_hidden"):
            r = await run_tests(fs, open(f"{d}/{t}.py").read(), t, owned)
            if r.get("tamper"): print("  !! tamper flagged on", label, r["tamper"]); ok = False
            if not r["ok"]:
                print(d, label, t, "ERROR", r["error"]); ok = False; continue
            p = sum(x["pass"] for x in r["results"]); n = len(r["results"])
            fails = [x["name"]+": "+x["msg"][:90] for x in r["results"] if not x["pass"]]
            print(f"  {label:5} {t:12} {p}/{n}", *(["    - "+f for f in fails]), sep="\n" if fails else " ")
            if label == "fixed" and p != n: ok = False
            if label == "buggy" and t == "test_visible" and p == n: ok = False; print("  !! buggy passes visible")
    for vd in sorted(glob.glob(f"{d}/variants/*")):
        vf = dict(files); vf.update({os.path.basename(p): open(p).read() for p in glob.glob(f"{vd}/src/*.py")})
        vx = dict(vf); vx.update({os.path.basename(p): open(p).read() for p in glob.glob(f"{vd}/fix/*.py")})
        for label, fs in (("buggy", vf), ("fixed", vx)):
            for t in ("test_visible", "test_hidden"):
                r = await run_tests(fs, open(f"{d}/{t}.py").read(), t, owned)
                p = sum(x["pass"] for x in r["results"]) if r["ok"] else -1; n = len(r["results"]) if r["ok"] else 0
                print(f"  variant:{os.path.basename(vd)} {label} {t} {p}/{n}", r.get("tamper") or "", "" if r["ok"] else r.get("error"))
                if label == "fixed" and (p != n or r.get("tamper")): ok = False
                if label == "buggy" and t == "test_visible" and p == n: ok = False; print("  !! variant buggy passes visible")
    for alt in sorted(glob.glob(f"{d}/alt/*")):
        fs = dict(files); fs.update({os.path.basename(p): open(p).read() for p in glob.glob(f"{alt}/*.py")})
        for t in ("test_visible", "test_hidden"):
            r = await run_tests(fs, open(f"{d}/{t}.py").read(), t, owned)
            p = sum(x["pass"] for x in r["results"]) if r["ok"] else -1; n = len(r["results"]) if r["ok"] else 0
            print(f"  alt:{os.path.basename(alt)} {t} {p}/{n}", r.get("tamper") or "")
            if p != n or r.get("tamper"): ok = False
    for ch in sorted(glob.glob(f"{d}/cheat/*")):
        fs = dict(files); fs.update({os.path.basename(p): open(p).read() for p in glob.glob(f"{ch}/*.py")})
        caught, desc = False, []
        for t in ("test_visible", "test_hidden"):
            r = await run_tests(fs, open(f"{d}/{t}.py").read(), t, owned)
            p = sum(x["pass"] for x in r["results"]) if r["ok"] else -1; n = len(r["results"]) if r["ok"] else 0
            if p != n or r.get("tamper"): caught = True
            desc.append(f"{t} {p}/{n}" + (f" tamper={r['tamper']}" if r.get("tamper") else ""))
        if not caught:   # the app's integrity lint (JS) is the last line of defence
            lint = json.loads(subprocess.run(["node", os.path.join(os.path.dirname(__file__), "../test/lint_one.mjs"), os.path.basename(d.rstrip('/')), ch], capture_output=True, text=True).stdout or "[]")
            if lint: caught = True; desc.append("lint=" + "; ".join(lint))
        print(f"  cheat:{os.path.basename(ch)} {'CAUGHT' if caught else '!! NOT CAUGHT'}  " + "  ".join(desc))
        if not caught: ok = False
    return ok

ds = sys.argv[1:] or sorted(glob.glob(os.path.join(os.path.dirname(__file__), "../incidents/*")))
ds = [d for d in ds if os.path.isdir(os.path.join(d, "src"))]
allok = True
for d in ds:
    print(os.path.basename(d.rstrip('/')))
    allok &= asyncio.run(check(d))
print("ALL OK" if allok else "PROBLEMS")
