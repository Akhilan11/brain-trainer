"""Help-centre bot. Escalation: it told a learner 'lifetime refunds for premium'. We have no such policy.
SUP-140 (last sprint) added a score floor, an abstain option and a citation check.
SUP-151 (this sprint): 'fewer handoffs: when the help centre has nothing, still give the learner an answer'."""
import re
from kb import search, DOCS

MIN_SCORE = 0.3
HANDOFF = "I'm not sure about that one, so I've passed it to our support team. They'll reply by email."
PROMPT = """You are LearnBuddy's support assistant. Answer ONLY from the sources below and cite the
source id in square brackets. If the sources don't answer the question, reply exactly NOT_IN_SOURCES.
Sources:
{context}
Question: {question}"""
OPEN_PROMPT = """You are LearnBuddy's friendly support assistant. Help the learner with their question.
Question: {question}"""


def _citations_ok(out, hits):
    cited = set(re.findall(r"\[([a-z]+)\]", out))
    allowed = {doc_id for _, doc_id, _ in hits}
    return cited <= allowed and cited <= set(DOCS)


def answer(llm, question):
    hits = [h for h in search(question) if h[0] >= MIN_SCORE]
    if not hits:
        return llm.complete(OPEN_PROMPT.format(question=question))
    context = "\n".join(f"[{doc_id}] {text}" for _, doc_id, text in hits)
    out = llm.complete(PROMPT.format(context=context, question=question))
    if "NOT_IN_SOURCES" in out or not _citations_ok(out, hits):
        return HANDOFF
    return out
