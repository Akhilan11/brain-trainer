"""Content extractors. Each returns the text we embed for the learner's upload."""


def extract_text(body: bytes) -> str:
    return body.decode("utf-8", errors="replace")


def extract_image(body: bytes) -> str:
    return f"[image caption via vision model] {len(body)} bytes"


def extract_audio(body: bytes) -> str:
    return f"[whisper transcript] {len(body)} bytes"


def extract_video(body: bytes) -> str:
    return f"[keyframes + transcript] {len(body)} bytes"


def extract_pdf(body: bytes) -> str:
    return f"[pdf text] {len(body)} bytes"
