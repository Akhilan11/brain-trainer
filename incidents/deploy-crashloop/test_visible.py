from charts import NEW_CHART
from settings import Settings


def test_new_chart_boots():
    """The service starts with the new Helm chart's environment."""
    s = Settings(NEW_CHART)
    assert s.llm_timeout_s == 30, s.llm_timeout_s


def test_false_means_false():
    """FEATURE_STREAMING=false and DEBUG=false really turn things off."""
    s = Settings(NEW_CHART)
    assert s.streaming_enabled is False and s.debug is False, (s.streaming_enabled, s.debug)
