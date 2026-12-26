"""Service settings, read from environment variables at startup.
Deploy #318 (new Helm chart + CONF-22 'typed settings parsing') went out at 14:02; every pod is now
in CrashLoopBackOff. Locally the service boots fine.

Ops standard (platform-ops wiki): durations in Helm values are Go-style strings such as
"1500ms", "30s" or "2m"; a bare number means seconds. Booleans are the strings true/false."""
import os
import re


class ConfigError(ValueError):
    pass


_SECONDS_PER = {"ms": 0.001, "s": 1, "m": 60}    # one unit, the one the attribute name promises


def _bool(raw, default=False):
    if raw is None or str(raw).strip() == "":
        return default
    v = str(raw).strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    raise ConfigError(f"not a boolean: {raw!r}")


def _seconds(raw, default):
    """Go-style duration string -> seconds (a bare number is seconds)."""
    if raw is None or str(raw).strip() == "":
        return default
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ms|s|m)?\s*", str(raw).lower())
    if not m:
        raise ConfigError(f"LLM_TIMEOUT: not a duration: {raw!r}")
    return float(m.group(1)) * _SECONDS_PER[m.group(2) or "s"]


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        missing = [k for k in ("MONGO_URL",) if not env.get(k)]
        if missing:
            raise ConfigError(f"missing required settings: {', '.join(missing)}")
        self.mongo_url = env["MONGO_URL"]
        self.llm_timeout_s = _seconds(env.get("LLM_TIMEOUT"), 30.0)
        if not 1 <= self.llm_timeout_s <= 300:
            raise ConfigError(f"LLM_TIMEOUT out of range: {self.llm_timeout_s} (allowed 1-300 s)")
        self.max_concurrency = int(env.get("MAX_CONCURRENCY", 32))
        self.streaming_enabled = _bool(env.get("FEATURE_STREAMING"), False)
        self.debug = _bool(env.get("DEBUG"), False)
