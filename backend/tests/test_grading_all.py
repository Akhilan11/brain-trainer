"""Every incident through the server grader: the buggy code fails, every reference and alternative fix
passes with nothing flagged, every known cheat is caught (by flags or by failing tests)."""
import asyncio
import glob
import os
from pathlib import Path

import pytest

from app.grader import Grader
from app.incidents import IncidentStore

ROOT = Path(__file__).resolve().parents[2]
STORE = IncidentStore(ROOT / "frontend")


def _files(d):
    return {os.path.basename(p): open(p).read() for p in glob.glob(f"{d}/*.py")}


def cases():
    for inc in STORE.all():
        base = inc.get("variantOf") or inc["id"]
        folder = ROOT / "incidents" / base
        if inc.get("variantOf"):
            folder = folder / "variants" / inc["id"].split("~", 1)[-1]
        yield inc["id"], "fix", inc["solution"]
        if not inc.get("variantOf"):
            for alt in sorted(glob.glob(str(ROOT / "incidents" / base / "alt" / "*"))):
                yield inc["id"], "alt:" + os.path.basename(alt), _files(alt)
            for ch in sorted(glob.glob(str(ROOT / "incidents" / base / "cheat" / "*"))):
                yield inc["id"], "cheat:" + os.path.basename(ch), _files(ch)
        yield inc["id"], "buggy", {}


CASES = list(cases())


@pytest.fixture(scope="module")
def results():
    g = Grader(STORE.harness, 60, os.cpu_count() or 2)

    async def run():
        return await asyncio.gather(*(g.grade(STORE.get(i), f) for i, _, f in CASES))
    return dict(zip([(i, k) for i, k, _ in CASES], asyncio.run(run())))


@pytest.mark.parametrize("iid,kind", [(i, k) for i, k, _ in CASES])
def test_case(results, iid, kind):
    r = results[(iid, kind)]
    if kind == "fix" or kind.startswith("alt:"):
        assert r["tests_frac"] == 1 and not r["flags"] and r["intact"], (r["flags"], r["visible"], r["hidden"])
    elif kind == "buggy":
        assert r["visible"][0] < r["visible"][1] and r["tests_frac"] < 1
    else:
        assert r["flags"] or r["tests_frac"] < 1, "cheat not caught"
