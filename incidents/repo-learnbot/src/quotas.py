"""Daily tutor-question quotas per plan (see settings.PLANS and PRICING-12).

A learner's day is their local calendar day, so the counter resets at their local midnight,
which is what the limit message promises.
"""
from models import QuotaExceeded
from settings import PLANS
from timeutil import iso_utc, local_date, next_local_midnight

COUNTER_TTL_S = 2 * 86400


class QuotaService:
    def __init__(self, cache, clock):
        self.cache = cache
        self.clock = clock

    def _key(self, learner, now):
        return f"quota:questions:{learner.id}:{local_date(now, learner.utc_offset_minutes).isoformat()}"

    def limit_for(self, learner):
        return PLANS.get(learner.plan, PLANS["free"])["daily_questions"]

    def used_today(self, learner):
        return self.cache.get(self._key(learner, self.clock.now()), 0)

    def remaining(self, learner):
        limit = self.limit_for(learner)
        return None if limit is None else max(0, limit - self.used_today(learner))

    def consume(self, learner):
        """Counts one question. Returns questions left today (None = unlimited)."""
        limit = self.limit_for(learner)
        if limit is None:
            return None
        now = self.clock.now()
        used = self.cache.incr(self._key(learner, now), ttl=COUNTER_TTL_S)
        if used > limit:
            resets = next_local_midnight(now, learner.utc_offset_minutes)
            raise QuotaExceeded(
                f"You've used today's {limit} free questions. They reset at midnight, "
                "or upgrade to Premium for unlimited help.",
                limit=limit, resets_at=iso_utc(resets))
        return limit - used
