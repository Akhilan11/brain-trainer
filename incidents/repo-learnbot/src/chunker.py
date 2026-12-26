"""Splits lesson text into overlapping chunks for the vector index."""


def chunk(text: str, size: int = 200, overlap: int = 40):
    if size <= overlap:
        raise ValueError("size must be larger than overlap")
    step = size - overlap
    return [text[i:i + size] for i in range(0, len(text) - size, step)]
