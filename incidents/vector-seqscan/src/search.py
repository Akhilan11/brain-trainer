"""Semantic search over lesson chunks (pgvector). Migration 0042 added the HNSW index last week,
but p95 went from 25 ms to 3 s and small schools say search 'returns almost nothing'."""


def migrate(table):
    # 0042_hnsw_index.sql
    table.create_index(method="hnsw", opclass="vector_l2_ops")


def configure(session):
    pass


def search(table, session, tenant, qvec, k=5):
    return table.execute({"op": "<=>", "qvec": qvec, "limit": k, "where": {"tenant": tenant}}, session)
