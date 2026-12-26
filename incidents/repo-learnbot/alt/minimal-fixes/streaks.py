"""Daily learning streaks.

Product rule (docs/streaks.md): a learner keeps their streak by practising at least once per
calendar day *in their own time zone* (the offset on their profile). A streak is still alive
until the end of the day after the last practice: practising yesterday but not yet today
does not break it.
"""
from timeutil import local_date

SECONDS_PER_DAY = 86_400


def _day_number(ts, utc_offset_minutes):
    # Whole days since the epoch. Integer maths is ~2x faster than building datetimes for
    # learners with thousands of events (19f3c55).
    return int((ts + utc_offset_minutes * 60) // SECONDS_PER_DAY)


def _runs(days_desc):
    """Lengths of consecutive-day runs, newest first."""
    runs, run = [], 1
    for a, b in zip(days_desc, days_desc[1:]):
        if a - b == 1:
            run += 1
        else:
            runs.append(run)
            run = 1
    runs.append(run)
    return runs


def current_streak(timestamps, utc_offset_minutes, now):
    days = sorted({_day_number(t, utc_offset_minutes) for t in timestamps if t <= now}, reverse=True)
    if not days:
        return 0
    if _day_number(now, utc_offset_minutes) - days[0] > 1:
        return 0        # missed a whole day
    return _runs(days)[0]


def longest_streak(timestamps, utc_offset_minutes):
    days = sorted({_day_number(t, utc_offset_minutes) for t in timestamps}, reverse=True)
    return max(_runs(days)) if days else 0


class StreakService:
    def __init__(self, practice, clock):
        self.practice = practice
        self.clock = clock

    def summary(self, learner):
        now = self.clock.now()
        off = learner.utc_offset_minutes
        ts = self.practice.timestamps(learner.id)
        today = local_date(now, off)
        return {
            "current": current_streak(ts, off, now),
            "longest": longest_streak(ts, off),
            "practised_today": any(local_date(t, off) == today for t in ts),
            "today": today.isoformat(),
        }
