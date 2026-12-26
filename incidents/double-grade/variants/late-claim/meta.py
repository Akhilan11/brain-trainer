META = dict(
    summary="GRADE-31 added a unique index on submission_id and raised the visibility timeout to 120 s. The grades table has no duplicate rows any more, but learners still get two certificate emails and LLM grading spend is still up 25%.",
    metrics=[("Duplicate grade rows", "0", "since GRADE-31"), ("Duplicate emails", "860", "this week"), ("LLM spend", "+25%", "")],
    logs=[
        "api     publish submission.created s-9912 (retried: broker ack timed out)",
        "worker-a s-9912 find_one -> None, grading",
        "worker-b s-9912 find_one -> None, grading",
        "email   certificate sent to L-77 (x2)",
        "store   insert s-9912: E11000 duplicate key: submission_id='s-9912' (ignored)",
        "llm     grading latency p99 41 s (provider congested)",
    ],
    trace=[(0, "consume s-9912 (worker-a)", 41500, "acked"), (1, "llm_grade", 41000, ""), (1, "send_certificate_email", 200, ""), (0, "consume s-9912 (worker-b, duplicate publish)", 41300, "acked"), (1, "llm_grade", 40800, "paid twice"), (1, "send_certificate_email", 200, "second email"), (1, "insert_one", 2, "DuplicateKeyError, ignored")],
    hints=[
        "The unique index works: there is only one row. Ask when, in handle(), that index gets a say.",
        "The duplicate check is a find_one before a 40-second LLM call, and the insert that the unique index guards happens after grading and emailing. Two deliveries in flight both see no row, both grade, both email; the loser's DuplicateKeyError arrives too late to stop anything.",
        "Make the insert the first step (an atomic claim with status 'grading'); on DuplicateKeyError return unless the earlier attempt failed, then grade, record the score, and record that the email was sent before sending it.",
    ],
    root="The worker checked for an existing row, then graded and emailed, and only inserted the row last, so the unique index arbitrated after the side effects; concurrent deliveries of the same submission (duplicate publishes) both passed the check and both paid for grading and sent an email.",
    fix="Claim the submission with the unique insert before any side effect and guard the email with a recorded flag, so only one delivery grades and emails.",
)
