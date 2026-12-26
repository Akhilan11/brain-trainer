"""Streak reminder emails.

Runs hourly (jobs.streak_reminders). A learner gets a reminder when it is REMINDER_HOUR_LOCAL
in their own time zone, they have a live streak, and they have not practised yet today.
The outbox dedupes by learner and local date, so a retried job never sends twice.
"""
from settings import REMINDER_HOUR_LOCAL
from streaks import current_streak
from timeutil import local_date, local_datetime

REMINDER_SUBJECT = "Keep your {streak}-day streak going"
REMINDER_TEXT = """Hi {first_name},

You're on a {streak}-day learning streak. A five-minute exercise today keeps it alive.

- Learnbot"""


class NotificationService:
    def __init__(self, learners, practice, outbox, clock, settings):
        self.learners = learners
        self.practice = practice
        self.outbox = outbox
        self.clock = clock
        self.settings = settings

    def _due(self, learner, now):
        off = learner.utc_offset_minutes
        if local_datetime(now, off).hour != REMINDER_HOUR_LOCAL:
            return 0
        ts = self.practice.timestamps(learner.id, since=now - 3 * 86400)
        if any(local_date(t, off) == local_date(now, off) for t in ts):
            return 0
        return current_streak(ts, off, now)

    def queue_streak_reminders(self):
        """Returns how many reminders were added to the outbox."""
        if not self.settings.reminders_enabled:
            return 0
        now = self.clock.now()
        queued = 0
        for learner in self.learners.all():
            streak = self._due(learner, now)
            if streak < 2:          # TODO(neha): product wants day-1 reminders for new learners too
                continue
            subject = REMINDER_SUBJECT.format(streak=streak)
            text = REMINDER_TEXT.format(first_name=learner.first_name, streak=streak)
            day = local_date(now, learner.utc_offset_minutes).isoformat()
            if self.outbox.add(learner.id, "streak_reminder", subject, text, f"streak:{learner.id}:{day}"):
                queued += 1
        return queued
