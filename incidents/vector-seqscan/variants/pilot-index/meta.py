META = dict(
    summary="Migration 0042 added a cosine HNSW index to lesson_chunks last week. Since then semantic search p95 went from 25 ms to 3 s for almost every school, while the pilot school says search has never been faster.",
    metrics=[("Search p95", "3.0 s", "was 25 ms"), ("Plan for big-college", "Seq Scan", "50k rows"), ("Pilot school p95", "4 ms", "index scan")],
    logs=[
        "EXPLAIN SELECT id FROM lesson_chunks WHERE tenant='big-college' ORDER BY emb <=> $1 LIMIT 5",
        "  Seq Scan on lesson_chunks  (rows=50000)  3000 ms",
        "EXPLAIN SELECT id FROM lesson_chunks WHERE tenant='tiny-school' ORDER BY emb <=> $1 LIMIT 5",
        "  Index Scan using lesson_chunks_emb_idx (vector_cosine_ops)  3.8 ms",
        "pgvector 0.8.0, hnsw.ef_search = 40",
        "autovacuum: lesson_chunks last analyzed 2 days ago",
    ],
    trace=[(0, "POST /v1/search", 3010, "tenant=big-college"), (1, "SELECT ... ORDER BY emb <=> $1 LIMIT 5", 3000, "Seq Scan, 50k rows"), (0, "POST /v1/search", 4, "tenant=tiny-school, Index Scan, 5 rows")],
    hints=[
        "The operator class matches the query this time, and one school is fast. Ask which queries this index is allowed to serve.",
        "Migration 0042 built a partial index (WHERE tenant = 'tiny-school'). Postgres only uses a partial index when the query's WHERE implies its predicate, so every other tenant gets a Seq Scan.",
        "Build one vector_cosine_ops HNSW index over all rows, and turn on hnsw.iterative_scan so selective tenant filters still return 5 rows once the index is shared.",
    ],
    root="The HNSW index was created as a partial index for the pilot tenant only, so Postgres could not use it for any other tenant's query and seq-scanned 50k rows; a shared index alone would then post-filter ef_search candidates and starve small tenants.",
    fix="Create the cosine HNSW index over the whole table and enable iterative scans for tenant-filtered queries.",
)
