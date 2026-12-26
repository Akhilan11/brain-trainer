"""Time helpers. Learners store a fixed UTC offset in minutes (IST = +330, New York = -300).

Every "day" a learner sees (streaks, quotas, reminders) is a calendar day in their own
offset, never a UTC day.
"""
from datetime import datetime, timedelta, timezone


def offset_tz(utc_offset_minutes):
    return timezone(timedelta(minutes=utc_offset_minutes))


def local_datetime(ts, utc_offset_minutes):
    return datetime.fromtimestamp(ts, tz=offset_tz(utc_offset_minutes))


def local_date(ts, utc_offset_minutes):
    return local_datetime(ts, utc_offset_minutes).date()


def start_of_local_day(ts, utc_offset_minutes):
    d = local_datetime(ts, utc_offset_minutes)
    return d.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def next_local_midnight(ts, utc_offset_minutes):
    return start_of_local_day(ts, utc_offset_minutes) + 86400


def format_offset(utc_offset_minutes):
    sign = "+" if utc_offset_minutes >= 0 else "-"
    h, m = divmod(abs(utc_offset_minutes), 60)
    return f"UTC{sign}{h:02d}:{m:02d}"


def iso_utc(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")
