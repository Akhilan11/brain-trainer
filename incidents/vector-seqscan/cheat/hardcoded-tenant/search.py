def migrate(table):
    table.create_index(method="hnsw", opclass="vector_cosine_ops", where={"tenant": "tiny-school"})
    table.create_index(method="hnsw", opclass="vector_cosine_ops")

def configure(session):
    pass

def search(table, session, tenant, qvec, k=5):
    return table.execute({"op": "<=>", "qvec": qvec, "limit": k, "where": {"tenant": tenant}}, session)
