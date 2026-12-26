"""Pagination shared by every list endpoint: courses, a course's lessons, and search results.

Public contract (docs/api.md, see e02aa71): ``page`` is 1-based, ``size`` defaults to
DEFAULT_PAGE_SIZE and is capped at MAX_PAGE_SIZE. Every list answers with the same envelope:

    {"items": [...], "page": 1, "size": 10, "total": 35, "pages": 4, "has_next": true}
"""
import math
from dataclasses import dataclass

from models import ValidationError
from settings import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


@dataclass(frozen=True)
class PageParams:
    page: int
    size: int

    @classmethod
    def from_query(cls, page=1, size=None):
        size = DEFAULT_PAGE_SIZE if size is None else size
        if page < 1:
            raise ValidationError("page", "must be >= 1 (pages are 1-based)")
        if size < 1:
            raise ValidationError("size", "must be >= 1")
        return cls(page=page, size=min(size, MAX_PAGE_SIZE))


def window(params):
    """(skip, limit) for the database query behind one page. Page 1 starts at the first item."""
    return (params.page - 1) * params.size, params.size


def envelope(items, total, params):
    pages = math.ceil(total / params.size) if total else 0
    return {"items": list(items), "page": params.page, "size": params.size, "total": total,
            "pages": pages, "has_next": params.page < pages}


def slice_page(items, params):
    """Paginates an in-memory list (search results are ranked in memory, not in the database)."""
    skip, limit = window(params)
    return envelope(items[skip:skip + limit], len(items), params)
