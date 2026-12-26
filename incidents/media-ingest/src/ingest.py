"""POST /v1/ingest  -> returns (status_code, body_dict)."""
from handlers import extract_text, extract_pdf

HANDLERS = {
    "text/plain": extract_text,
    "application/pdf": extract_pdf,
}


def ingest(headers: dict, body: bytes):
    ctype = headers["Content-Type"]
    handler = HANDLERS[ctype]
    text = handler(body)
    return 200, {"chars": len(text), "preview": text[:60]}


def handle_request(headers, body):
    """Framework wrapper: any exception becomes a 500, like an unhandled FastAPI error."""
    try:
        return ingest(headers, body)
    except Exception as e:  # noqa
        return 500, {"error": "Internal Server Error", "detail": repr(e)}
