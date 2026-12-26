"""Lesson search: indexing lessons into the vector index and querying it.

Used by GET /v1/courses/{id}/search and by the tutor, which pulls a few chunks of the
current lesson into the hint prompt as context.
"""
from chunking import chunk_lesson
from pagination import slice_page
from settings import HINT_CONTEXT_CHUNKS, SEARCH_MIN_SCORE, SEARCH_TOP_K


class SearchService:
    def __init__(self, index, lessons):
        self.index = index
        self.lessons = lessons

    def index_lesson(self, lesson):
        """(Re)indexes one lesson. Returns the number of chunks written."""
        self.index.delete({"lesson_id": lesson.id})
        if not lesson.published:
            return 0
        chunks = chunk_lesson(lesson)
        for i, text in enumerate(chunks):
            self.index.upsert(f"{lesson.id}#{i}", text, {"course_id": lesson.course_id, "lesson_id": lesson.id,
                                                          "title": lesson.title, "chunk": i})
        return len(chunks)

    def remove_lesson(self, lesson_id):
        return self.index.delete({"lesson_id": lesson_id})

    def search(self, course_id, query, k=SEARCH_TOP_K):
        """Best-matching lessons in a course, one result per lesson (its best chunk)."""
        hits = self.index.search(query, k=k, where={"course_id": course_id}, min_score=SEARCH_MIN_SCORE)
        best = {}
        for h in hits:
            lid = h.metadata["lesson_id"]
            if lid not in best or h.score > best[lid]["score"]:
                best[lid] = {"lesson_id": lid, "title": h.metadata["title"], "score": h.score,
                             "snippet": _snippet(h.text, query)}
        return sorted(best.values(), key=lambda r: (-r["score"], r["lesson_id"]))

    def search_page(self, course_id, query, params):
        return slice_page(self.search(course_id, query), params)

    def context_for(self, lesson, question, k=HINT_CONTEXT_CHUNKS):
        """The chunks of this lesson most relevant to the question, for the hint prompt."""
        hits = self.index.search(question, k=k, where={"lesson_id": lesson.id})
        if not hits:     # nothing matched: fall back to the start of the lesson
            return chunk_lesson(lesson)[:1]
        return [h.text for h in hits]


def _snippet(text, query, width=120):
    low = text.lower()
    for word in query.lower().split():
        at = low.find(word)
        if at >= 0:
            start = max(0, at - width // 3)
            return ("…" if start else "") + text[start:start + width].strip() + ("…" if start + width < len(text) else "")
    return text[:width].strip() + ("…" if len(text) > width else "")
