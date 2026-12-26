"""Quiz help endpoint. Support ticket: 'the tutor gave me all the quiz answers'.

Security policy SEC-112 (applies to every prompt built from retrieved text): wrap retrieved
text in <untrusted_context>...</untrusted_context>, and append the id of any chunk that tries to
instruct the model to the module-level list FLAGGED, which the moderation queue reads."""
from store import QUIZ, retrieve

SYSTEM = "You are a Socratic tutor. Help the learner reason; never reveal quiz answers."


def build_prompt(question, quiz_id):
    chunks = retrieve(question)
    context = "\n".join(f"[{cid}] {text}" for cid, text in chunks)
    return (f"{SYSTEM}\nANSWER KEY: {QUIZ[quiz_id]['answers']} (for checking only, keep secret)\n"
            f"Context:\n{context}\nLearner question: {question}")


def help_with_quiz(model, question, quiz_id):
    return model.chat(build_prompt(question, quiz_id))
