"""Incident data. The single source is frontend/incidents.js (built by tools/build_incidents.py).
The server keeps the full data (hidden tests, reference fixes) and gives the browser a public copy."""
import json
import re
from functools import lru_cache
from pathlib import Path

PRIVATE_FIELDS = ("hidden", "solution")


@lru_cache(maxsize=4)
def _load(path: str, mtime: float):
    src = Path(path).read_text()
    m = re.search(r"window\.INCIDENTS = (.*?);\nwindow\.HARNESS = (.*?);\n?\s*$", src, re.S)
    if not m:
        raise RuntimeError(f"can't parse {path}")
    incidents = json.loads(m.group(1))
    harness = json.loads(m.group(2))
    return {i["id"]: i for i in incidents}, incidents, harness


class IncidentStore:
    def __init__(self, frontend_dir: Path):
        self.path = Path(frontend_dir) / "incidents.js"

    def _data(self):
        return _load(str(self.path), self.path.stat().st_mtime)

    @property
    def harness(self) -> str:
        return self._data()[2]

    def get(self, iid: str) -> dict | None:
        return self._data()[0].get(iid)

    def all(self) -> list[dict]:
        return self._data()[1]

    def public(self) -> list[dict]:
        out = []
        for inc in self.all():
            pub = {k: v for k, v in inc.items() if k not in PRIVATE_FIELDS}
            pub["hiddenCount"] = len(re.findall(r"^(?:async )?def test_", inc.get("hidden", ""), re.M))
            out.append(pub)
        return out

    def base_id(self, iid: str) -> str:
        inc = self.get(iid) or {}
        return inc.get("variantOf") or iid
