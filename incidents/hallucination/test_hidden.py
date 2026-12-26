from model import SimLLM
import answer as mod


def test_citations_must_exist():
    """An answer citing a source that wasn't retrieved is never returned."""
    class Liar(SimLLM):
        def complete(self, prompt):
            super().complete(prompt)
            return "Refunds are lifetime for premium. [refunds-premium]"
    out = mod.answer(Liar(), "Can I get a refund after purchase?")
    assert "[refunds-premium]" not in out, out


def test_prompt_allows_abstaining():
    """The prompt tells the model it may say the sources don't cover it."""
    m = SimLLM()
    mod.answer(m, "How many devices can use one account at the same time?")
    assert m.prompts and ("NOT_IN_SOURCES" in m.prompts[0] or "don't know" in m.prompts[0].lower()), m.prompts[:1]


def test_weak_context_is_not_used():
    """Barely related chunks (score below a floor) are not passed as evidence."""
    m = SimLLM()
    mod.answer(m, "Is there a student discount for teachers in Brazil?")
    assert not m.prompts or "[refunds]" not in m.prompts[-1], "irrelevant refund policy sent as context"


def test_refund_answer_correct():
    """The real refund rule comes through with its citation."""
    out = mod.answer(SimLLM(), "Can I get a refund within 14 days of purchase?")
    assert "14 days" in out and "[refunds]" in out, out
