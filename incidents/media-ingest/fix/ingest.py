"""POST /v1/ingest  -> returns (status_code, body_dict)."""
from handlers import extract_text, extract_pdf, extract_image, extract_audio, extract_video

HANDLERS = {
    "text/plain": extract_text,
    "text/markdown": extract_text,
    "application/pdf": extract_pdf,
}
FAMILY = {"image": extract_image, "audio": extract_audio, "video": extract_video}
MAX_BYTES = 25 * 1024 * 1024


def _media_type(headers):
    # Header names are case-insensitive and values may carry parameters (charset, boundary).
    raw = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    return raw.split(";")[0].strip().lower()


def ingest(headers: dict, body: bytes):
    mtype = _media_type(headers)
    if not mtype:
        return 400, {"error": "missing Content-Type"}
    if len(body) > MAX_BYTES:
        return 413, {"error": "file too large"}
    handler = HANDLERS.get(mtype) or FAMILY.get(mtype.split("/")[0])
    if handler is None:
        return 415, {"error": f"unsupported media type {mtype}"}
    text = handler(body)
    return 200, {"chars": len(text), "preview": text[:60]}


def handle_request(headers, body):
    """Framework wrapper: any exception becomes a 500, like an unhandled FastAPI error."""
    try:
        return ingest(headers, body)
    except Exception as e:  # noqa
        return 500, {"error": "Internal Server Error", "detail": repr(e)}
