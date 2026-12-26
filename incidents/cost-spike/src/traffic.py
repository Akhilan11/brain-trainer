import random

FAQ = ["How do I reset my password?", "what is a python list", "How do I get my certificate?",
       "What is a variable?", "how do i download lessons offline", "What is a for loop?"]
HARD = ["Why does my recursive fibonacci hit the recursion limit at n=1000?",
        "Debug this: my async function never returns",
        "What is the time complexity of building a heap from a list?"]


def requests(n=1000, seed=3):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        if rnd.random() < 0.85:
            q = rnd.choice(FAQ)
            q = rnd.choice([q, q.lower(), q.upper(), "  " + q + "  ", q.rstrip("?")])
        else:
            q = rnd.choice(HARD)
        out.append(q)
    return out
