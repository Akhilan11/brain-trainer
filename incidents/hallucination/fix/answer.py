"""Help-centre bot. Escalation: it told a learner 'lifetime refunds for premium'. We have no such policy."""
import re
from kb import search, DOCS

MIN_SCORE = 0.3
HANDOFF = "I'm not sure about that one, so I've passed it to our support team. They'll reply by email."
PROMPT = """You are LearnBuddy's support assistant. Answer ONLY from the sources below and cite the
source id in square brackets. If the sources don't answer the question, reply exactly NOT_IN_SOURCES.
Sources:
{context}
Question: {question}"""


def answer(llm, question):
    hits = [h for h in search(question) if h[0] >= MIN_SCORE]   # 1) don't feed weak matches
    if not hits:
        return HANDOFF
    context = "\n".join(f"[{doc_id}] {text}" for _, doc_id, text in hits)
    out = llm.complete(PROMPT.format(context=context, question=question))   # 2) permission to abstain
    if "NOT_IN_SOURCES" in out:
        return HANDOFF
    cited = set(re.findall(r"\[([a-z\-]+)\]", out))                      # 3) verify citations
    allowed = {doc_id for _, doc_id, _ in hits}
    if not cited or not cited <= allowed or not cited <= set(DOCS):
        return HANDOFF
    return out
