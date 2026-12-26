"""Service settings, read from environment variables at startup.
Deploy #318 (new Helm chart) went out at 14:02; every pod is now in CrashLoopBackOff.

Ops standard (platform-ops wiki): durations in Helm values are Go-style strings such as
"1500ms", "30s" or "2m"; a bare number means seconds. Booleans are the strings true/false."""
import os


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.mongo_url = env["MONGO_URL"]
        self.llm_timeout_s = int(env["LLM_TIMEOUT"])
        self.max_concurrency = int(env.get("MAX_CONCURRENCY", 32))
        self.streaming_enabled = env.get("FEATURE_STREAMING", False)
        self.debug = env.get("DEBUG", False)
