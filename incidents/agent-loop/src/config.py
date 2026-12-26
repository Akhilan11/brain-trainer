"""Agent settings (product + SRE agreed limits, see RFC-112)."""
MODEL = "tutor-large-2025-02"
TEMPERATURE = 0.3
RECURSION_LIMIT = 25
MAX_TOOL_CALLS = 5
FALLBACK = "Sorry, I couldn't finish that just now. Please try again in a moment."
TOOL_TIMEOUT_S = 4.0
