"""Long-running tutoring chat. Learners who study for an hour start getting 400 errors.

CHAT-140 (last sprint): trim history to the model's context window before every request,
always keeping the system prompt and whole exchanges."""
from tokens import FakeChatModel, count_messages, CONTEXT_LIMIT

SYSTEM = {"role": "system", "content": "You are Ada, a patient Python tutor. Never give full solutions to graded exercises. " * 3}


class TutorSession:
    def __init__(self, model=None):
        self.model = model or FakeChatModel()
        self.history = [SYSTEM]

    def _fit(self, turns):
        while turns and count_messages([SYSTEM, *turns]) > CONTEXT_LIMIT:
            turns = turns[2:]
        return turns

    def build_messages(self, user_text):
        user = {"role": "user", "content": user_text}
        return [SYSTEM, *self._fit(self.history[1:]), user]

    def ask(self, user_text):
        messages = self.build_messages(user_text)
        reply = self.model.chat(messages)
        self.history = self.history + [messages[-1], reply]
        return reply["content"]
