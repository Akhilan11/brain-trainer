"""Semantic search over lesson chunks (pgvector). Migration 0042 added the HNSW index last week,
but p95 went from 25 ms to 3 s for most schools."""

PILOT_TENANTS = ("tiny-school",)


def migrate(table):
    # 0042_hnsw_index.sql (built on the pilot schools first to keep the index build short)
    for tenant in PILOT_TENANTS:
        table.create_index(method="hnsw", opclass="vector_cosine_ops", where={"tenant": tenant})


def configure(session):
    pass


def search(table, session, tenant, qvec, k=5):
    return table.execute({"op": "<=>", "qvec": qvec, "limit": k, "where": {"tenant": tenant}}, session)
