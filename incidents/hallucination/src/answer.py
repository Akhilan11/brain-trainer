"""Help-centre bot. Escalation: it told a learner 'lifetime refunds for premium'. We have no such policy."""
from kb import search

PROMPT = """You are LearnBuddy's helpful support assistant. Answer the learner's question.
Context:
{context}
Question: {question}"""


def answer(llm, question):
    hits = search(question)
    context = "\n".join(f"[{doc_id}] {text}" for _, doc_id, text in hits)
    return llm.complete(PROMPT.format(context=context, question=question))
