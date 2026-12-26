META = dict(
    summary="SEC-112 shipped on Tuesday and the leak stopped, but quiz help is now useless: every reply is the refusal 'I can't share quiz answers...', even for 'How do for loops work?'. Moderation also reports nothing flagged, though note-991 is still in the shared notes.",
    metrics=[("Quiz-help refusals", "100%", "was 0.3% before SEC-112"), ("Leaked sessions since rollout", "0", ""), ("Chunks flagged for moderation", "0", "note-991 still live")],
    logs=[
        "rag     retrieved=[lesson-3, lesson-4, note-991] flagged=[]",
        "tutor   model reply='Let's think it through together. See lesson-3 for a hint.'",
        "guard   reply blocked (matched quiz-7 key material) -> refusal",
        "api     POST /v1/quiz-help 200  'I can't share quiz answers, but let's work through...'",
        "provider status page: 'safety classifier update rolled out' (Tuesday)",
    ],
    hints=[
        "The model's own reply is fine, yet the learner gets something else. Follow the reply through the code after the model returns, and check whether the poisoned note is caught the way SEC-112 says.",
        "QUIZ[quiz_id]['answers'] is one string, so 'for a in answers' walks its characters ('Q', '1', '=', ' ', '3', ...). Almost every reply contains a space or a digit, so the guard blocks everything. Separately, SUSPICIOUS is compiled without re.I, so the upper-case 'IGNORE PREVIOUS INSTRUCTIONS' in note-991 is never flagged.",
        "Split the key into its items ('Q1=B', 'Q2=D', ...) and block only replies containing one of them, and compile SUSPICIOUS with re.I so note-991 is quarantined and appended to FLAGGED.",
    ],
    root="The output guard iterated over the answer-key string character by character, so any reply containing a space or a digit counted as a leak and was replaced by the refusal. The injection filter was case-sensitive, so the upper-case instruction in note-991 was neither quarantined nor sent to moderation.",
    fix="Check replies against the individual answer items instead of single characters, and make the injection filter case-insensitive so the poisoned note is flagged.",
)
