META = dict(
    summary="SUP-140 added a score floor, an abstain option and citation checks to the help bot last sprint. This week it told a learner that premium members get lifetime refunds again, and support had to honour it.",
    metrics=[("Unsupported answers", "6%", "from eval sample"), ("Handoffs", "-40%", "since SUP-151"), ("Escalations", "+12", "this week")],
    logs=[
        "bot  q='Do premium members get lifetime access to the mobile app beta?'",
        "bot  retrieved=[refunds 0.0, devices 0.0] min_score=0.3 kept=0",
        "bot  reply='Yes! Premium members get a lifetime refund at any time, no questions asked. [refunds-premium]'",
        "bot  handoff=false",
        "bot  model=tutor-large temperature=0.7",
    ],
    trace=[(0, "POST /v1/help", 1500, "status=200"), (1, "kb.search", 8, "best score 0.0, nothing above the floor"), (1, "llm", 1450, "prompt has no sources"), (1, "citation check", 0, "not run")],
    hints=[
        "The floor did its job: nothing was retrieved. Follow what the code does next on that path.",
        "With no hits, answer() sends OPEN_PROMPT, which has no sources and no NOT_IN_SOURCES option, and returns the reply unchecked. On the grounded path, the citation regex only matches [a-z]+, so an invented id like [refunds-premium] isn't seen and an empty set passes the subset check.",
        "Return the handoff when nothing passes the floor, match citation ids with hyphens and digits, and treat an answer with no valid citation as a handoff.",
    ],
    root="A change to cut handoffs sent questions with no retrieved sources to the model with an open prompt that had no abstain option and no citation check, so it invented a policy; the citation check also ignored hyphenated ids, so an empty set of citations counted as verified.",
    fix="Hand off when retrieval finds nothing, and verify that every answer has at least one citation and that every cited id, hyphens included, was retrieved.",
)
