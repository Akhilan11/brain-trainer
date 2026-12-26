"""Background jobs. Registered on the task queue at startup by app.create_app."""
import caching


def register_jobs(queue, svc):
    @queue.task("reindex_lesson")
    def reindex_lesson(lesson_id):
        lesson = svc.lessons.get(lesson_id)
        if lesson is None:
            return svc.search.remove_lesson(lesson_id)
        return svc.search.index_lesson(lesson)

    @queue.task("reindex_course")
    def reindex_course(course_id):
        total = 0
        for lesson in svc.lessons.all_for_course(course_id):
            total += svc.search.index_lesson(lesson)
        # Lesson text changed, so cached hints may quote stale context.
        caching.invalidate_namespace(svc.cache, "hint")
        return total

    @queue.task("streak_reminders")
    def streak_reminders():
        return svc.notifications.queue_streak_reminders()

    @queue.task("purge_sessions")
    def purge_sessions():
        return svc.sessions.purge_expired()

    # TODO(sam): nightly usage rollup for the cost dashboard (LLM tokens per course).
    return queue
