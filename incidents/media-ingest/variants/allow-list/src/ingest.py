"""POST /v1/ingest  -> returns (status_code, body_dict)."""
from handlers import extract_text, extract_pdf, extract_image, extract_audio

# Supported uploads (MEDIA-88 added screenshots and voice notes from the iOS app)
HANDLERS = {
    "text/plain": extract_text,
    "application/pdf": extract_pdf,
    "image/png": extract_image,
    "image/jpeg": extract_image,
    "audio/mpeg": extract_audio,
}


def ingest(headers: dict, body: bytes):
    ctype = headers.get("Content-Type", "")
    handler = HANDLERS.get(ctype)
    if handler is None:
        raise ValueError(f"No handler for content-type {ctype!r}")
    text = handler(body)
    return 200, {"chars": len(text), "preview": text[:60]}


def handle_request(headers, body):
    """Framework wrapper: any exception becomes a 500, like an unhandled FastAPI error."""
    try:
        return ingest(headers, body)
    except Exception as e:  # noqa
        return 500, {"error": "Internal Server Error", "detail": repr(e)}
