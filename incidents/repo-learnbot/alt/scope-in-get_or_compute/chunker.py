"""Splits lesson text into overlapping chunks for the vector index."""


def chunk(text: str, size: int = 200, overlap: int = 40):
    if size <= overlap:
        raise ValueError("size must be larger than overlap")
    if not text:
        return []
    step = size - overlap
    out = []
    for i in range(0, len(text), step):
        out.append(text[i:i + size])
        if i + size >= len(text):   # this chunk already reaches the end
            break
    return out
