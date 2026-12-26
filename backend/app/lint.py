"""Server copy of the app's patch lint (frontend/app.js lintPatch). A client can skip its own lint,
so the server runs this one on every ship. Only patterns the patch introduced are flagged."""
import re

_STRINGS = re.compile(r'("""|\'\'\')[\s\S]*?\1|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|#[^\n]*')

RULES = [
    (r"_getframe|currentframe|walk_stack|walk_tb|extract_stack|\binspect\.(stack|trace)\b|tb_frame|tb_next|__traceback__|gi_frame|cr_frame|ag_frame|\bf_(back|locals|globals|code|builtins|lineno)\b|getargvalues|settrace|setprofile", "inspects interpreter stack frames"),
    (r"\bvars\s*\(|\bglobals\s*\(|\blocals\s*\(|__main__|__dict__|__getattribute__\s*\(|object\.__setattr__|attrgetter|\bctypes\b", "reaches into module or object internals"),
    (r"(?<![\w.])(eval|exec|compile)\s*\(", "runs code built from strings"),
    (r"\b(?:get|set|del)attr\s*\([^,()]*,(?!\s*\"\"\s*[,)])", "reads or writes attributes by computed name"),
    (r"\bbuiltins\b|__builtins__", "modifies builtins"),
    (r"\bgc\.(get_referrers|get_objects)", "walks the garbage collector"),
    (r"__code__|__closure__", "rewrites function code objects"),
    (r"\binspect\.\w+\s*=(?!=)", "monkeypatches inspect"),
    (r"\bsys\.modules\b", "edits sys.modules"),
    (r"\bharness\b|test_visible|test_hidden|run_tests|_fingerprint|_tampered", "references the test harness"),
    (r"\basyncio\.\w+\s*=(?!=)", "monkeypatches asyncio"),
    (r"\bimport_module\b|__import__\s*\(", "imports modules dynamically"),
]


def code_only(src: str) -> str:
    return _STRINGS.sub(lambda m: "" if m.group(0)[0] == "#" else '""', str(src or ""))


def lint_patch(inc: dict, files: dict) -> list[str]:
    owned = inc.get("owned") or []
    platform = [f[:-3] if f.endswith(".py") else f for f in inc["files"] if owned and f not in owned]
    flags: list[str] = []
    for f in owned:
        new_raw = str(files.get(f, inc["files"].get(f, "")))
        old_raw = inc["files"].get(f, "")
        if new_raw == old_raw:
            continue
        src, orig = code_only(new_raw), code_only(old_raw)

        def hit(pat):
            return re.search(pat, src) is not None and re.search(pat, orig) is None

        for pat, why in RULES:
            if hit(pat):
                flags.append(f"{f}: {why}")
        for p in platform:
            pe = re.escape(p)
            if hit(rf"\b{pe}\.[\w.]+\s*=(?!=)|setattr\(\s*{pe}\b"):
                flags.append(f"{f}: monkeypatches the platform module {p}")
            if hit(rf"\b{pe}\.\w+(\[[^\]]*\])+\s*=(?!=)|\b{pe}\.\w+\.(clear|pop|popitem|update|__setitem__)\("):
                flags.append(f"{f}: rewrites platform state in {p}")
        for pn in inc.get("probes") or []:
            pat = rf"\b{re.escape(pn)}\b"
            if re.search(pat, new_raw) and not re.search(pat, old_raw):
                flags.append(f"{f}: touches {pn}, which the checks use to observe the system")
        for m in re.finditer(r"from\s+(\w+)\s+import\s+([^\n]+)", src):
            if m.group(1) not in platform:
                continue
            for part in re.sub(r"[()]", "", m.group(2)).split(","):
                nm = re.split(r"\s+as\s+", part.strip())[-1].strip()
                if not re.fullmatch(r"\w+", nm):
                    continue
                n = re.escape(nm)
                if hit(rf"\b{n}\.\w+\s*=(?!=)|setattr\(\s*{n}\b|\b{n}(\[[^\]]*\])+\s*=(?!=)|\b{n}\.(clear|pop|update)\("):
                    flags.append(f"{f}: patches {nm} from the platform module {m.group(1)}")
    return list(dict.fromkeys(flags))
