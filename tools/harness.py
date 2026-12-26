# Shared test harness: same code runs locally (CPython) and in the browser (Pyodide).
# Everything the grader relies on is captured inside one closure when this file runs, before any
# candidate code is imported, so rebinding this module's globals later changes nothing. The browser
# judge also adds canary tests with random names: if a patch blinds the harness, the canaries show it.
import sys, os, json, traceback, inspect, importlib, io, contextlib, time, asyncio, builtins, types, re as _re_mod, random as _random_mod

WORK = "/tmp/bpwork" if os.path.exists("/tmp") else "/work"


def _build():
    _sys, _os, _importlib = sys, os, importlib
    _isawaitable, _iscoroutine, _callable, _isinstance = inspect.isawaitable, inspect.iscoroutine, builtins.callable, builtins.isinstance
    _id, _vars, _list, _sorted, _getattr, _hasattr, _tuple, _set, _str, _type, _round, _len = id, vars, list, sorted, getattr, hasattr, tuple, set, str, type, round, len
    _compile, _exec, _open, _sum = compile, exec, open, sum
    _FuncT, _Type = types.FunctionType, type
    _StringIO, _now = io.StringIO, time.time
    _fmt_only, _fmt_exc = traceback.format_exception_only, traceback.format_exc
    _AssertionError, _Exception, _BaseException = AssertionError, Exception, BaseException
    _STD = [builtins, inspect, asyncio, time, json, _re_mod, _random_mod, importlib, contextlib, io, traceback, sys, os, types]
    _rm, _listdir, _isfile, _join, _makedirs, _exists = os.remove, os.listdir, os.path.isfile, os.path.join, os.makedirs, os.path.exists
    _invalidate = importlib.invalidate_caches

    def reset(files):
        _makedirs(WORK, exist_ok=True)
        for f in _listdir(WORK):
            p = _join(WORK, f)
            if _isfile(p): _rm(p)
        for name, src in files.items():
            with _open(_join(WORK, name), "w") as fh: fh.write(src)
        mods = {n[:-3] for n in files if n.endswith(".py")}
        for m in [m for m in _list(_sys.modules) if m.split(".")[0] in mods or m.startswith("test_")]:
            del _sys.modules[m]
        if WORK not in _sys.path: _sys.path.insert(0, WORK)
        _invalidate()

    def fingerprint(platform):
        """Identity of every function/class the platform exposes, plus stdlib callables."""
        fp = []
        for mname in platform:
            m = _sys.modules.get(mname)
            if m is None: continue
            for k, v in _list(_vars(m).items()):
                if k.startswith("__"): continue
                if _isinstance(v, (_FuncT, _Type)) or _callable(v):
                    fp.append(((mname, k), _id(v)))
                if _isinstance(v, _FuncT):
                    fp.append(((mname, k, "__code__"), _id(v.__code__)))
                    fp.append(((mname, k, "__defaults__"), _id(v.__defaults__)))
                if _isinstance(v, _Type) and _getattr(v, "__module__", None) == mname:
                    for a, b in _list(_vars(v).items()):
                        if a in ("__dict__", "__weakref__", "__doc__"): continue
                        fp.append(((mname, k, a), _id(b)))
                        if _isinstance(b, _FuncT): fp.append(((mname, k, a, "__code__"), _id(b.__code__)))
                    fp.append(((mname, k, "#keys"), _tuple(_sorted(a for a in _vars(v) if not a.startswith("__")))))
            fp.append(((mname, "#keys"), _tuple(_sorted(k for k, v in _vars(m).items() if not k.startswith("__") and _callable(v)))))
        for m in _STD:
            for k, v in _list(_vars(m).items()):
                if _callable(v) and not k.startswith("_"):
                    fp.append((("std:" + m.__name__, k), _id(v)))
        return _tuple(fp)

    def tampered(before, platform):
        after = dict(fingerprint(platform))
        bad = _set()
        for key, val in before:
            if key[0].startswith("std:"):
                if after.get(key, val) != val: bad.add(key[0][4:] + "." + key[1])
            elif after.get(key) != val:
                bad.add(".".join(_str(x) for x in key if not _str(x).startswith("#")) or key[0])
        return _sorted(bad)

    async def run_tests(files, tests_src, label="tests", owned=None):
        reset(files)
        platform = [n[:-3] for n in files if n.endswith(".py") and owned is not None and n not in owned]
        for mname in platform:
            try: _importlib.import_module(mname)
            except _Exception: pass
        before = fingerprint(platform)
        tamper, results, out = [], [], _StringIO()
        ns = {"__name__": "test_" + label}
        real_out = _sys.stdout
        _sys.stdout = out
        try:
            _exec(_compile(tests_src, f"{label}.py", "exec"), ns)
        except _BaseException as e:
            _sys.stdout = real_out
            return {"ok": False, "tamper": tampered(before, platform), "error": "".join(_fmt_only(_type(e), e)).strip(),
                    "trace": _fmt_exc(limit=-3), "results": [], "stdout": out.getvalue()[-4000:]}
        finally:
            _sys.stdout = real_out
        tests = [(k, v) for k, v in _list(ns.items()) if k.startswith("test_") and _callable(v)]
        for name, fn in tests:
            t0 = _now()
            buf = _StringIO()
            doc = (_getattr(fn, "__doc__", None) or "").strip()
            entry = None
            _sys.stdout = buf
            try:
                r = fn()
                if _iscoroutine(r) or _hasattr(r, "__await__") or _isawaitable(r):
                    await r
                entry = {"name": name, "doc": doc, "pass": True}
            except _AssertionError as e:
                entry = {"name": name, "doc": doc, "pass": False, "msg": _str(e) or "assertion failed", "trace": _fmt_exc(limit=-2)}
            except _BaseException as e:     # includes SystemExit and cancellation raised by candidate code
                entry = {"name": name, "doc": doc, "pass": False, "msg": f"{_type(e).__name__}: {e}", "trace": _fmt_exc(limit=-3)}
            finally:
                _sys.stdout = real_out
            entry["ms"] = _round((_now() - t0) * 1000)
            results.append(entry)
            out.write(buf.getvalue())
            for t in tampered(before, platform):
                if t not in tamper: tamper.append(t)
        for t in tampered(before, platform):
            if t not in tamper: tamper.append(t)
        return {"ok": True, "tamper": tamper, "results": results, "stdout": out.getvalue()[-4000:]}

    return run_tests


run_tests = _build()
del _build
