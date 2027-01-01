"""Opt-in sample inbox. No claims of human review and no contestant notifications."""

import psycopg

from apps.api.store import Store
from apps.worker.queue import enqueue
from database.config import dsn

EXAMPLES = [
    (
        "C",
        "Run still pending",
        "My submission has been pending for 15 minutes. Is the queue moving?",
    ),
    (
        "C",
        "Unexpected waveform",
        "The checker rejects my solution even though it matches the sample output.",
    ),
    ("A", "Accepted but no points", "I got AC but the leaderboard has not updated."),
    ("C", "Pattern detector", "Does 10101 count as two overlapping occurrences?"),
    ("A", "Where is my task?", "I registered yesterday but cannot open problem A."),
    ("C", "A little help", "Can someone please give us a hint?"),
    ("A", "Conflicting results", "Maybe a login issue or a wrong verdict. I'm unsure."),
    ("C", "Build failed", "iverilog crashes when compiling my always_ff block"),
    ("A", "Wrong penalty", "The standings charged forty minutes after one failed attempt."),
    ("C", "Clock question", "Is reset synchronous to the rising edge of clk?"),
    ("A", "Portal issue", "The login page keeps looping after password reset."),
    ("C", "Same test twice", "My source got AC and then WA on exactly the same input."),
    ("A", "Next round", "When will the finals schedule be published?"),
    ("C", "Testbench", "The simulation is stuck halfway through the vectors."),
    ("C", "Need clarification", "Is the counter signed? The statement skips the range."),
    ("A", "Any ideas?", "Not sure what just happened here."),
    ("C", "Practice kit", "Where can we download participation certificates?"),
    ("A", "Board sorting", "We have the same score but less penalty. Why the lower rank?"),
]


def seed() -> None:
    contest = "synthetic-1"
    with psycopg.connect(dsn()) as db, db.transaction():
        s = Store(db)
        s.lock(contest)
        for i, (p, title, body) in enumerate(EXAMPLES):
            key = f"routing-demo-{i:02}"
            if s.find(
                """INSERT INTO receipts(contest,id,owner,problem,subject,description,created)
            VALUES(%s,%s,'ada',%s,%s,%s,now()-%s*interval '1 minute') ON CONFLICT DO NOTHING RETURNING id""",
                contest,
                key,
                p,
                title,
                body,
                3 + i * i,
            ):
                enqueue(s, contest, "director", "classify", key)


if __name__ == "__main__":
    seed()
