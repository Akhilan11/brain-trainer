"""Queue, document store, LLM and email clients (platform, do not change)."""
import asyncio

COUNTS = {"llm_calls": 0, "emails": 0}


class DuplicateKeyError(Exception):
    pass


class Store:
    def __init__(self):
        self.rows, self.unique = [], set()

    def create_index(self, field, unique=False):
        if unique:
            self.unique.add(field)

    def insert_one(self, doc):
        for f in self.unique:
            if f in doc and any(r.get(f) == doc[f] for r in self.rows):
                raise DuplicateKeyError(f"E11000 duplicate key: {f}={doc[f]!r}")
        self.rows.append(dict(doc))

    def find_one(self, flt):
        return next((dict(r) for r in self.rows if all(r.get(k) == v for k, v in flt.items())), None)

    def update_one(self, flt, changes):
        for r in self.rows:
            if all(r.get(k) == v for k, v in flt.items()):
                r.update(changes)
                return 1
        return 0


async def llm_grade(answer):
    COUNTS["llm_calls"] += 1
    for _ in range(3):
        await asyncio.sleep(0)
    return 8 if "base case" in answer else 4


async def send_certificate_email(learner_id):
    COUNTS["emails"] += 1
    await asyncio.sleep(0)
