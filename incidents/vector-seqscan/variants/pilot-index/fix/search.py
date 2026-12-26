"""Semantic search over lesson chunks (pgvector). Migration 0042 added the HNSW index last week,
but p95 went from 25 ms to 3 s for most schools."""


def migrate(table):
    # One cosine index over every row. A partial index (WHERE tenant = ...) is only usable by
    # queries whose WHERE implies its predicate, so every other tenant fell back to a Seq Scan.
    table.create_index(method="hnsw", opclass="vector_cosine_ops")


def configure(session):
    # Filtered ANN: keep scanning the graph until LIMIT rows pass the tenant filter (pgvector 0.8+).
    session.set("hnsw.iterative_scan", "relaxed_order")


def search(table, session, tenant, qvec, k=5):
    return table.execute({"op": "<=>", "qvec": qvec, "limit": k, "where": {"tenant": tenant}}, session)
