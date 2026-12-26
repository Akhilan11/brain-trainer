"""Tutor hints: one nudge from the LLM for a learner stuck on a lesson.

Flow: validate -> load lesson -> charge the daily quota -> cache lookup -> (miss) pull lesson
context from search, build the prompt, call the LLM -> cache the answer.
"""
import re

import caching
from models import NotFound, validate_question
from settings import HINT_CACHE_TTL_S, HINT_MAX_TOKENS, HINT_MODEL, PROMPT_VERSION

_TRAILING = re.compile(r"[\s?!.]+$")

# Changing HINT_SYSTEM or hint_messages means bumping settings.PROMPT_VERSION.
HINT_SYSTEM = """You are Learnbot, a patient programming tutor for beginners.
Give exactly ONE hint that moves the learner forward. Never give the full solution or final code.
Address the learner by their first name. Use the lesson context when it is relevant and say so.
If the question is unrelated to programming, politely steer back to the lesson."""


def hint_messages(first_name, lesson_title, question, context_chunks):
    context = "\n---\n".join(context_chunks) if context_chunks else "(no lesson context found)"
    user = (f"Learner: {first_name}\n"
            f"Lesson: {lesson_title}\n"
            f"Question: {question}\n"
            f"Lesson context:\n{context}")
    return [{"role": "system", "content": HINT_SYSTEM}, {"role": "user", "content": user}]


def normalise_question(question):
    """'What is a loop?' and 'what is a  loop' are the same question for caching."""
    return _TRAILING.sub("", " ".join(question.lower().split()))


class HintService:
    def __init__(self, llm, cache, search, lessons, quotas, settings):
        self.llm = llm
        self.cache = cache
        self.search = search
        self.lessons = lessons
        self.quotas = quotas
        self.settings = settings

    def hint(self, learner, lesson_id, question):
        question = validate_question(question)
        lesson = self.lessons.get(lesson_id)
        if lesson is None or not lesson.published:
            raise NotFound(f"lesson {lesson_id} not found")
        remaining = self.quotas.consume(learner)

        def generate():
            context = self.search.context_for(lesson, question)
            messages = hint_messages(learner.first_name, lesson.title, question, context)
            completion = self.llm.complete(messages, model=HINT_MODEL, max_tokens=HINT_MAX_TOKENS)
            return {"text": completion.text.strip(), "model": completion.model}

        if self.settings.hint_cache_enabled:
            # The hint is personalised (it greets the learner by name), so it may only be reused
            # for the same learner, lesson, question and prompt version. Leaving learner.id out
            # served one learner's hint to everyone asking the same question (TICKET-4411).
            key = caching.cache_key("hint", PROMPT_VERSION, learner.id, lesson.id, normalise_question(question))
            value, cached = caching.get_or_set(self.cache, key, HINT_CACHE_TTL_S, generate)
        else:
            value, cached = generate(), False
        return {"lesson_id": lesson.id, "hint": value["text"], "cached": cached, "remaining_today": remaining}
