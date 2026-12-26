"""Daily question quota for the AI tutor (pricing page: free = 50 questions/day, premium = unlimited)."""
FREE_DAILY_LIMIT = 50


def allowed(user: dict, used_today: int) -> bool:
    if user.get("plan") == "premium":
        return True
    return used_today < FREE_DAILY_LIMIT


def limit_message(user: dict) -> str:
    return "You've used today's 50 free questions. They reset at midnight, or upgrade for unlimited help."
