from ingest import handle_request


def test_text_still_works():
    """Plain text uploads keep working."""
    code, _ = handle_request({"Content-Type": "text/plain"}, b"hello")
    assert code == 200, code


def test_png_upload():
    """A PNG screenshot of homework is accepted."""
    code, body = handle_request({"Content-Type": "image/png"}, b"\x89PNG....")
    assert code == 200, f"{code} {body}"


def test_audio_upload():
    """A WAV voice note is accepted."""
    code, body = handle_request({"Content-Type": "audio/wav"}, b"RIFF....")
    assert code == 200, f"{code} {body}"
