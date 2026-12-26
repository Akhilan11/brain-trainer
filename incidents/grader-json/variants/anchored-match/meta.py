META = dict(
    summary="GRADE-58 hardened the grader last sprint (JSON-only prompt, extraction, schema check, one repair, fallback), yet about 1 in 3 answers still fail. They now come back as 500s from the grading API with 'no JSON object in reply', even when the reply plainly contains one.",
    metrics=[("Grading API 500s", "33%", "was 0.5%"), ("Replies with fences or prose", "33%", "new model"), ("Repair prompts sent", "1.1%", ""), ("needs_review fallbacks", "0", "")],
    logs=[
        "grader  raw='{\"score\": 8, \"feedback\": \"Good.\"}'  -> score=8",
        "grader  raw='```json\\n{\"score\": 6, \"feedback\": \"Close.\"}\\n```'  ValueError: no JSON object in reply",
        "grader  raw='Sure! Here is the grade:\\n{\"score\": 3, ...}'  ValueError: no JSON object in reply",
        "grader  raw='{\"score\": 42, \"feedback\": \"wow\"}'  GradeSchemaError -> repair prompt sent (1/1)",
        "api     POST /v1/grade 500  ValueError escaped grade()",
    ],
    hints=[
        "The failing replies clearly contain a JSON object, yet the extractor says there is none. Look at how the pattern is applied, and at what happens to that error afterwards.",
        "re.match only matches at the start of the string, so a reply that begins with a ``` fence or with prose never matches. The plain ValueError it raises isn't in the except tuple, so it escapes grade() as a 500 instead of triggering a repair.",
        "Use _OBJECT.search(raw) to find the object anywhere in the reply, and catch ValueError (JSONDecodeError and GradeSchemaError both subclass it) so every bad reply gets one repair and then the needs_review fallback.",
    ],
    root="The extractor used re.match, which only matches at the start of the string, so fenced or prose-wrapped replies were reported as having no JSON object. That plain ValueError was not one of the exceptions the repair loop caught, so it escaped grade() and broke the never-raises contract.",
    fix="Search for the object anywhere in the reply and catch ValueError so every unusable reply is repaired once and then falls back to needs_review.",
)
