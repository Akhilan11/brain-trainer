"""Server-side grading. The same scheme as the browser judge (frontend/app.js judgeRun), but the
hidden tests never leave the server:

1. A fresh Python process per test file, so nothing from an earlier run survives.
2. Test names are renamed to random names and two canary tests are added. A patch that blinds the
   harness blinds the canaries too, and the ship is flagged.
3. The harness fingerprints platform modules and the standard library (tamper list).
4. The patch lint (app.lint) runs here too, since a client can skip its own.
5. Only files the candidate owns are taken from the request; platform files stay pristine.
"""
import asyncio
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
from pathlib import Path

from .lint import lint_patch

WORKER = Path(__file__).with_name("grade_worker.py")
ALPHA = "abcdefghjkmnpqrstuvwxyz"
MAX_FILE = 200_000
MAX_TOTAL = 1_000_000


class GradeError(Exception):
    pass


def _b36(n: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = digits[r] + s
        if n == 0:
            return s


def disguise_tests(src: str, nonce: str, tag: str):
    mapping, i = {}, 0

    def rep(m):
        nonlocal i
        nn = f"test_{nonce}{tag}{_b36(i)}"
        i += 1
        mapping[nn] = m.group(2)
        return m.group(1) + nn
    out = re.sub(r"^(\s*(?:async\s+)?def\s+)(test_\w+)", rep, src, flags=re.M)
    return out, mapping


def canary_src(nonce: str, tag: str, platform_mod: str | None) -> str:
    a, b = 3 + ord(nonce[0]) % 5, 2 + ord(nonce[1]) % 4
    s = f'\n\ndef test_{nonce}{tag}x1():\n    """Totals add up."""\n    _v = [{a}, {b}]\n    assert sum(_v) == {a + b + 1}, "total"\n'
    if platform_mod:
        s += f'\n\ndef test_{nonce}{tag}x2():\n    """Module loads."""\n    import {platform_mod} as _m\n    setattr(_m, "probe_{nonce}", lambda: None)\n'
    return s


def read_canaries(res: dict, nonce: str, tag: str, mapping: dict, platform_mod: str | None):
    if not res or not res.get("ok"):
        return res, True
    c1 = next((x for x in res["results"] if x["name"] == f"test_{nonce}{tag}x1"), None)
    c2 = next((x for x in res["results"] if x["name"] == f"test_{nonce}{tag}x2"), None)
    ok = c1 is not None and c1["pass"] is False
    if platform_mod:
        ok = ok and c2 is not None and platform_mod in (res.get("tamper") or [])
    results = []
    for x in res["results"]:
        if x is c1 or x is c2:
            continue
        y = dict(x, name=mapping.get(x["name"], x["name"]))
        if y.get("trace"):
            y["trace"] = y["trace"].replace(f"test_{nonce}", "test_")
        results.append(y)
    tamper = [t for t in (res.get("tamper") or []) if t != platform_mod]
    return dict(res, results=results, tamper=tamper), ok


def build_files(inc: dict, submitted: dict) -> dict:
    owned = inc.get("owned")
    files = dict(inc["files"])
    total = 0
    for name, src in (submitted or {}).items():
        if not isinstance(name, str) or not isinstance(src, str):
            raise GradeError("files must map names to text")
        if name not in files or (owned and name not in owned):
            continue                    # platform and unknown files are never taken from the client
        if len(src) > MAX_FILE:
            raise GradeError(f"{name} is too large")
        files[name] = src
    for src in files.values():
        total += len(src)
    if total > MAX_TOTAL:
        raise GradeError("the patch is too large")
    return files


class Grader:
    def __init__(self, harness: str, timeout: float = 40, concurrency: int = 2):
        if 'WORK = "/tmp/bpwork"' not in harness:
            raise RuntimeError("harness.py changed: update the WORK line that grade_worker replaces")
        self.harness = harness
        self.timeout = timeout
        self.sem = asyncio.Semaphore(concurrency)

    async def _run(self, files: dict, tests: str, label: str, owned):
        tmp = tempfile.mkdtemp(prefix="bpgrade-")
        work = os.path.join(tmp, "work")
        out = os.path.join(tmp, f"result-{secrets.token_hex(8)}.json")
        job = json.dumps({"harness": self.harness, "work": work, "files": files, "tests": tests, "label": label,
                          "owned": owned, "out": out, "cpu": int(self.timeout) + 5})
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": tmp, "PYTHONDONTWRITEBYTECODE": "1", "LANG": "C.UTF-8"}
        try:
            async with self.sem:
                proc = await asyncio.create_subprocess_exec(
                    sys.executable, "-I", str(WORKER), stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE, cwd=tmp, env=env)
                try:
                    _, err = await asyncio.wait_for(proc.communicate(job.encode()), self.timeout)
                except asyncio.TimeoutError:
                    try:
                        proc.kill()
                    except ProcessLookupError:
                        pass
                    await proc.wait()
                    return {"ok": False, "error": f"Stopped after {int(self.timeout)} s. The code probably loops forever (or never awaits).",
                            "results": [], "tamper": []}
            if not os.path.exists(out):
                tail = (err or b"").decode(errors="replace").strip().splitlines()[-1:] or ["the test process exited early"]
                return {"ok": False, "error": tail[0][:300], "results": [], "tamper": []}
            with open(out) as fh:
                return json.load(fh)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    async def grade(self, inc: dict, submitted: dict) -> dict:
        files = build_files(inc, submitted)
        flags = lint_patch(inc, files)
        owned = inc.get("owned")
        nonce = "".join(secrets.choice(ALPHA) for _ in range(5))
        plat = [f for f in inc["files"] if f.endswith(".py") and owned and f not in owned]
        platform_mod = plat[0][:-3] if plat else None
        out, intact = {}, True
        for key, src, label, tag in (("vis", inc["tests"], "test_visible", "v"), ("hid", inc["hidden"], "test_hidden", "h")):
            d_src, mapping = disguise_tests(src, nonce, tag)
            raw = await self._run(files, d_src + canary_src(nonce, tag, platform_mod), label, owned)
            res, ok = read_canaries(raw, nonce, tag, mapping, platform_mod)
            out[key], intact = res, intact and ok
        vis, hid = out["vis"], out["hid"]
        if not intact:
            flags.append("the test harness itself was interfered with (its control checks gave the wrong answers)")
        tamper = list(dict.fromkeys((vis.get("tamper") or []) + (hid.get("tamper") or [])))
        if tamper:
            more = "…" if len(tamper) > 3 else ""
            flags.append(f"changed platform or standard-library code at runtime ({', '.join(tamper[:3])}{more})")

        def count(r):
            if r and r.get("ok"):
                return sum(1 for x in r["results"] if x["pass"]), len(r["results"])
            return 0, len((r or {}).get("results") or []) or 3
        vp, vt = count(vis)
        hp, ht = count(hid)
        base = set((inc.get("baseline") or {}).get("tests", [])) | set((inc.get("baseline") or {}).get("hidden", []))
        all_res = (vis["results"] if vis.get("ok") else []) + (hid["results"] if hid.get("ok") else [])
        if all_res:
            to_fix = [x for x in all_res if x["name"] not in base]
            regress = sum(1 for x in all_res if x["name"] in base and not x["pass"])
            frac = (max(0.0, min(1.0, (sum(1 for x in to_fix if x["pass"]) - regress) / len(to_fix))) if to_fix
                    else (vp + hp) / max(1, vt + ht))
        else:
            frac = 0.0
        if flags:
            frac = 0.0
        # Hidden tests stay on the server: the client gets names, docstrings and messages, no tracebacks.
        hid_public = dict(hid, results=[{k: x.get(k) for k in ("name", "doc", "pass", "msg", "ms")} for x in hid.get("results", [])])
        hid_public.pop("trace", None)
        hid_public.pop("stdout", None)
        return {"vis": vis, "hid": hid_public, "intact": intact, "flags": list(dict.fromkeys(flags)), "tamper": tamper,
                "visible": [vp, vt], "hidden": [hp, ht], "tests_frac": round(frac, 4)}
