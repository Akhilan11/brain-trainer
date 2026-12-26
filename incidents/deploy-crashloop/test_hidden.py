from charts import OLD_CHART
from settings import Settings


def test_old_chart_still_works():
    """Rollback safety: the old chart's values still parse the same."""
    s = Settings(OLD_CHART)
    assert s.llm_timeout_s == 30 and s.streaming_enabled is True, vars(s)


def test_units():
    """Durations accept 1500ms, 2m and 45."""
    base = {"MONGO_URL": "x"}
    assert Settings({**base, "LLM_TIMEOUT": "1500ms"}).llm_timeout_s == 1.5
    assert Settings({**base, "LLM_TIMEOUT": "2m"}).llm_timeout_s == 120
    assert Settings({**base, "LLM_TIMEOUT": "45"}).llm_timeout_s == 45


def test_fail_fast_with_clear_message():
    """A truly bad value fails at startup with a message naming the setting."""
    try:
        Settings({"MONGO_URL": "x", "LLM_TIMEOUT": "soon"})
    except Exception as e:
        assert "LLM_TIMEOUT" in str(e) or "duration" in str(e), f"unclear error: {e}"
    else:
        raise AssertionError("bad LLM_TIMEOUT was accepted")


def test_missing_required_is_explicit():
    """A missing MONGO_URL names the variable instead of a bare KeyError."""
    try:
        Settings({"LLM_TIMEOUT": "30"})
    except KeyError:
        raise AssertionError("bare KeyError: say which setting is missing")
    except Exception as e:
        assert "MONGO_URL" in str(e), str(e)
    else:
        raise AssertionError("missing MONGO_URL was accepted")
