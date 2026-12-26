"""minimongo: in-memory stand-in for the MongoDB driver (platform team, read-only).

Supports the subset of the driver API learnbot uses: insert/find/update/delete, filters with
$eq/$ne/$gt/$gte/$lt/$lte/$in/$nin/$exists/$or, dotted paths, sort/skip/limit cursors and
unique indexes. Documents are copied on the way in and out, like a real database round trip.
"""
import copy
import itertools


class DuplicateKeyError(Exception):
    pass


_MISSING = object()


def _get(doc, path):
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return _MISSING
    return cur


def _cmp(value, op, arg):
    if op == "$exists":
        return (value is not _MISSING) == bool(arg)
    if op == "$in":
        return value is not _MISSING and value in arg
    if op == "$nin":
        return value is _MISSING or value not in arg
    if op == "$ne":
        return value is _MISSING or value != arg
    if value is _MISSING:
        return False
    if op == "$eq":
        return value == arg
    try:
        if op == "$gt":
            return value > arg
        if op == "$gte":
            return value >= arg
        if op == "$lt":
            return value < arg
        if op == "$lte":
            return value <= arg
    except TypeError:
        return False
    raise ValueError(f"unsupported operator {op}")


def matches(doc, flt):
    for key, cond in (flt or {}).items():
        if key == "$or":
            if not any(matches(doc, sub) for sub in cond):
                return False
            continue
        value = _get(doc, key)
        if isinstance(cond, dict) and cond and all(k.startswith("$") for k in cond):
            if not all(_cmp(value, op, arg) for op, arg in cond.items()):
                return False
        elif value is _MISSING or value != cond:
            return False
    return True


class Cursor:
    def __init__(self, docs, projection=None):
        self._docs = docs
        self._projection = projection
        self._sort = []
        self._skip = 0
        self._limit = 0

    def sort(self, key, direction=1):
        self._sort = list(key) if isinstance(key, (list, tuple)) else [(key, direction)]
        return self

    def skip(self, n):
        if n < 0:
            raise ValueError("skip must be >= 0")
        self._skip = n
        return self

    def limit(self, n):
        if n < 0:
            raise ValueError("limit must be >= 0")
        self._limit = n
        return self

    def _project(self, doc):
        if not self._projection:
            return copy.deepcopy(doc)
        keep = {k for k, v in self._projection.items() if v}
        return {k: copy.deepcopy(v) for k, v in doc.items() if k in keep or k == "_id"}

    def __iter__(self):
        docs = list(self._docs)
        for key, direction in reversed(self._sort):
            present = [d for d in docs if _get(d, key) is not _MISSING]
            absent = [d for d in docs if _get(d, key) is _MISSING]
            present.sort(key=lambda d: _get(d, key), reverse=direction < 0)
            docs = absent + present if direction > 0 else present + absent
        docs = docs[self._skip:]
        if self._limit:
            docs = docs[:self._limit]
        return (self._project(d) for d in docs)

    def to_list(self):
        return list(self)


class Collection:
    def __init__(self, name):
        self.name = name
        self._docs = []
        self._seq = itertools.count(1)
        self._unique = []
        self.stats = {"find": 0, "insert": 0, "update": 0, "delete": 0}

    def create_index(self, field, unique=False):
        if unique and field not in self._unique:
            self._unique.append(field)
        return f"{field}_1"

    def _check_unique(self, doc, ignore=None):
        for field in self._unique + ["_id"]:
            v = _get(doc, field)
            if v is _MISSING:
                continue
            for other in self._docs:
                if other is not ignore and _get(other, field) == v:
                    raise DuplicateKeyError(f"{self.name}: duplicate key {field}={v!r}")

    def insert_one(self, doc):
        doc = copy.deepcopy(doc)
        doc.setdefault("_id", f"{next(self._seq):08x}")
        self._check_unique(doc)
        self._docs.append(doc)
        self.stats["insert"] += 1
        return doc["_id"]

    def insert_many(self, docs):
        return [self.insert_one(d) for d in docs]

    def find(self, flt=None, projection=None):
        self.stats["find"] += 1
        return Cursor([d for d in self._docs if matches(d, flt)], projection)

    def find_one(self, flt=None):
        for d in self.find(flt):
            return d
        return None

    def count_documents(self, flt=None):
        return sum(1 for d in self._docs if matches(d, flt))

    def update_one(self, flt, update, upsert=False):
        self.stats["update"] += 1
        target = next((d for d in self._docs if matches(d, flt)), None)
        if target is None:
            if not upsert:
                return 0
            base = {k: v for k, v in (flt or {}).items() if not k.startswith("$") and not isinstance(v, dict)}
            base.update(update.get("$setOnInsert", {}))
            self.insert_one(base)
            target = self._docs[-1]
        before = copy.deepcopy(target)
        for op, fields in update.items():
            for k, v in fields.items():
                if op == "$set":
                    target[k] = copy.deepcopy(v)
                elif op == "$inc":
                    target[k] = target.get(k, 0) + v
                elif op == "$push":
                    target.setdefault(k, []).append(copy.deepcopy(v))
                elif op == "$unset":
                    target.pop(k, None)
                elif op != "$setOnInsert":
                    raise ValueError(f"unsupported update operator {op}")
        try:
            self._check_unique(target, ignore=target)
        except DuplicateKeyError:
            target.clear()
            target.update(before)
            raise
        return 1

    def delete_many(self, flt):
        self.stats["delete"] += 1
        keep = [d for d in self._docs if not matches(d, flt)]
        n = len(self._docs) - len(keep)
        self._docs = keep
        return n


class Database:
    def __init__(self, name="learnbot"):
        self.name = name
        self._collections = {}

    def __getitem__(self, name):
        if name not in self._collections:
            self._collections[name] = Collection(name)
        return self._collections[name]

    def collection_names(self):
        return sorted(self._collections)
