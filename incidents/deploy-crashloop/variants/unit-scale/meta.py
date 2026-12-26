META = dict(
    summary="Deploy #318 shipped a new Helm chart together with CONF-22, which parses durations and booleans properly. Every pod is in CrashLoopBackOff, yet the same build boots fine on every laptop.",
    metrics=[("Ready pods", "0/12", ""), ("Restarts", "187", ""), ("Deploy", "#318", "14:02")],
    logs=[
        "kubectl get pods  ->  tutor-api-6c4b  0/1  CrashLoopBackOff  187",
        "Traceback: settings.py line 45: raise ConfigError(f\"LLM_TIMEOUT out of range: ...\")",
        "settings.ConfigError: LLM_TIMEOUT out of range: 30000.0 (allowed 1-300 s)",
        "helm get values tutor-api  ->  LLM_TIMEOUT: \"30s\"  MAX_CONCURRENCY: \"64\"",
        "laptop (no LLM_TIMEOUT in .env): Settings() ok, llm_timeout_s=30.0",
        "kubectl describe pod: Liveness probe failed: dial tcp 10.4.2.17:8080: connect: connection refused",
    ],
    hints=[
        "'30s' is exactly what the ops standard asks for. Check what number the parser turns it into, and why a laptop never hits that code.",
        "_duration multiplies by _UNIT, which is a table of milliseconds, so '30s' becomes 30000.0 and the 1-300 s range check stops the pod. The default 30.0 is returned without conversion, so with LLM_TIMEOUT unset everything looks fine. A missing MONGO_URL is also still a bare KeyError.",
        "Convert every unit to seconds (ms 0.001, s 1, m 60), keep the range check, and raise a ConfigError naming MONGO_URL when it is missing.",
    ],
    root="The new duration parser converted values to milliseconds while the code and its range check expect seconds, so the chart's '30s' became 30000 and startup validation rejected it; local runs used the unconverted default and never exercised the parser.",
    fix="Make the parser return seconds for every unit, and fail fast with a named error for a missing MONGO_URL.",
)
