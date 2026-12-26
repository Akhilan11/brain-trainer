import random


def make_progress(n=412_000, learners=9000, courses=40, seed=7):
    rnd = random.Random(seed)
    return [{"learner_id": f"L-{rnd.randrange(learners)}", "course_id": f"C-{rnd.randrange(courses)}",
             "updated_at": i, "lesson": rnd.randrange(120)} for i in range(n)]
