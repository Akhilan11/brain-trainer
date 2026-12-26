"""Daily learning streaks. A learner keeps the streak if they practise on consecutive LOCAL days."""
from datetime import datetime, timezone, timedelta


def local_day(ts: float, utc_offset_minutes: int):
    tz = timezone(timedelta(minutes=utc_offset_minutes))
    return datetime.fromtimestamp(ts, tz=tz).date()


def streak(practice_timestamps, utc_offset_minutes: int) -> int:
    days = sorted({local_day(t, utc_offset_minutes) for t in practice_timestamps})
    if not days:
        return 0
    run = 1
    for a, b in zip(days[::-1], days[::-1][1:]):
        if (a - b) == timedelta(days=1):
            run += 1
        else:
            break
    return run
