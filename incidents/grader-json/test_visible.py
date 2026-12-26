from llm import ScriptedLLM
from grader import grade


def test_plain_json():
    """Clean JSON still parses."""
    r = grade(ScriptedLLM(['{"score": 8, "feedback": "Good."}']), "q", "a")
    assert r["score"] == 8, r


def test_fenced_json():
    """The model's new habit of wrapping JSON in ```json fences is handled."""
    r = grade(ScriptedLLM(['```json\n{"score": 6, "feedback": "Close."}\n```']), "q", "a")
    assert r["score"] == 6, r


def test_prose_around_json():
    """Text before or after the JSON object is ignored."""
    r = grade(ScriptedLLM(['Sure! Here is the grade:\n{"score": 3, "feedback": "Missing the base case."}\nHope it helps']), "q", "a")
    assert r["score"] == 3, r
