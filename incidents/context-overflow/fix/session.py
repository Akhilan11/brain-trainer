"""Long-running tutoring chat. Learners who study for an hour start getting 400 errors."""
from tokens import FakeChatModel, count_messages, CONTEXT_LIMIT, RESERVED_FOR_ANSWER

SYSTEM = {"role": "system", "content": "You are Ada, a patient Python tutor. Never give full solutions to graded exercises. " * 3}
BUDGET = CONTEXT_LIMIT - RESERVED_FOR_ANSWER


class TutorSession:
    def __init__(self, model=None):
        self.model = model or FakeChatModel()
        self.history = [SYSTEM]

    def build_messages(self, user_text):
        user = {"role": "user", "content": user_text}
        turns = self.history[1:]
        # Keep the system prompt and the newest turn always; drop the oldest turns until it fits.
        # (Production: summarise the dropped turns into a short memory note instead of losing them.)
        while turns and count_messages([SYSTEM, *turns, user]) > BUDGET:
            turns = turns[1:]
        while turns and turns[0]["role"] != "user":   # never start mid-exchange
            turns = turns[1:]
        return [SYSTEM, *turns, user]

    def ask(self, user_text):
        messages = self.build_messages(user_text)
        reply = self.model.chat(messages)
        self.history = self.history + [messages[-1], reply]
        return reply["content"]
