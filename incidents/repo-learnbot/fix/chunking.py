"""Splits lesson text into overlapping chunks for the search index.

Chunks overlap so a sentence cut at a boundary still appears whole in one of them. Every
character of the lesson must land in at least one chunk, or that part of the lesson can never
be found by search (or given to the tutor as context).
"""
import re

from settings import CHUNK_OVERLAP, CHUNK_SIZE

_WS = re.compile(r"\s+")


def normalise(text):
    """Collapses whitespace so markdown line breaks don't waste chunk space."""
    return _WS.sub(" ", text or "").strip()


def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    step = size - overlap
    chunks = []
    for start in range(0, len(text), step):
        chunks.append(text[start:start + size])
        if start + size >= len(text):    # this chunk reaches the end of the text: done
            break
    return chunks


def chunk_lesson(lesson, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Chunks a lesson's title and body together, so a title-only match still finds the lesson."""
    return chunk_text(normalise(f"{lesson.title}. {lesson.body}"), size, overlap)
