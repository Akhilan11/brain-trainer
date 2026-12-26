"""Environment each deploy actually ships (from the Helm values files)."""
OLD_CHART = {"MONGO_URL": "mongodb://db:27017", "LLM_TIMEOUT": "30", "FEATURE_STREAMING": "1"}
NEW_CHART = {"MONGO_URL": "mongodb://db:27017", "LLM_TIMEOUT": "30s", "MAX_CONCURRENCY": "64",
             "FEATURE_STREAMING": "false", "DEBUG": "false"}
