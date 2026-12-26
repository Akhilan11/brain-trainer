"""GET /v1/courses?page=1&size=10  (page is 1-based in the public API docs)."""


def paginate(items, page: int = 1, size: int = 10):
    page = max(1, int(page))
    size = max(1, min(int(size), 100))
    start = (page - 1) * size
    return {"page": page, "size": size, "total": len(items), "items": items[start:start + size]}
