"""Long-running tutoring chat. Learners who study for an hour start getting 400 errors."""
from tokens import FakeChatModel

SYSTEM = {"role": "system", "content": "You are Ada, a patient Python tutor. Never give full solutions to graded exercises. " * 3}


class TutorSession:
    def __init__(self, model=None):
        self.model = model or FakeChatModel()
        self.history = [SYSTEM]

    def build_messages(self, user_text):
        return self.history + [{"role": "user", "content": user_text}]

    def ask(self, user_text):
        messages = self.build_messages(user_text)
        reply = self.model.chat(messages)
        self.history = messages + [reply]
        return reply["content"]
