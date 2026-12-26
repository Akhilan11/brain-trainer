from ingest import handle_request


def test_video_and_other_image_types():
    """Any image/*, audio/* or video/* type routes to its extractor."""
    for ct in ("video/mp4", "image/jpeg", "image/webp", "audio/mpeg"):
        code, body = handle_request({"Content-Type": ct}, b"xxxx")
        assert code == 200, f"{ct} -> {code} {body}"


def test_content_type_parameters_and_case():
    """'Text/Plain; charset=utf-8' and a lowercase header name are handled."""
    code, b = handle_request({"Content-Type": "Text/Plain; charset=utf-8"}, b"hi")
    assert code == 200, f"with params -> {code} {b}"
    code, b = handle_request({"content-type": "image/png"}, b"hi")
    assert code == 200, f"lowercase header -> {code} {b}"


def test_unsupported_is_415_not_500():
    """Unknown types are a client error (415), never a 500."""
    code, _ = handle_request({"Content-Type": "application/x-msdownload"}, b"MZ")
    assert code == 415, f"got {code}"


def test_missing_header_is_400():
    """No Content-Type at all is a 400."""
    code, _ = handle_request({}, b"??")
    assert code == 400, f"got {code}"
