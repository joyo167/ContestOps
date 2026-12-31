"""Repeatable synthetic imports, never a reset."""

import json
from datetime import timedelta
from random import Random
from typing import Any

import psycopg

from database.config import ROOT, dsn
from database.importer import ingest
from packages.contracts.inputs import parse_candidates
from packages.domain.simulation import Correction
from packages.domain.snapshot import Snapshot

TITLES = {
    "A": "Parity check",
    "B": "Ring buffer",
    "C": "Overlapping detector",
    "D": "Clock divider",
    "E": "Signal routing",
    "F": "Memory arbiter",
}


def regional() -> dict[str, Any]:
    rng = Random(10101)
    cid = "regional"
    players = [f"Team-{i:03}" for i in range(1, 161)]
    attempts: list[list[str | int]] = []
    revisions = []
    for i, p in enumerate(players):
        skill = rng.random()
        for j, q in enumerate(TITLES):
            if i >= 158 and q != "C":
                continue
            if i < 158 and j and rng.random() > 1.08 - j * 0.16 + skill * 0.17:
                continue
            minute = 5 + 18 * j + rng.randrange(10 + 14 * j)
            for n in range(3):
                sid = f"r{len(attempts) + 1:04}"
                state = (
                    "AC" if rng.random() < 0.53 + 0.36 * skill - 0.095 * j + 0.07 * n else "WA"
                )
                if i >= 158:
                    state = "AC" if i == 158 else "WA"
                attempts.append([cid, sid, p, q, minute, "min"])
                if len(attempts) % 47 == 0:
                    revisions.append([cid, sid, 1, sid + "-queued", "PENDING"])
                    revisions.append([cid, sid, 2, sid + "-final", state])
                else:
                    revisions.append([cid, sid, 1, sid + "-final", state])
                minute += rng.randrange(3, 16)
                if state == "AC" or i >= 158:
                    break
    return dict(
        source="synthetic-v1",
        title="Circuit Regional",
        minutes=240,
        observed="2026-02-07T13:00:00Z",
        problems=TITLES,
        snapshot=dict(
            contest=cid,
            participants=players,
            problems=list(TITLES),
            start="2026-02-07T09:00:00Z",
            epoch=1,
            attempts=attempts,
            revisions=revisions,
        ),
    )


def cases(db: psycopg.Connection, s: Snapshot, old: Snapshot, fixture: dict[str, Any]) -> None:
    c = s.contest.id
    small = c == "synthetic-1"
    players = sorted(s.contest.participants)
    start = s.contest.clock.start
    corrections = (
        {
            r.original.attempt: r.verdict.value
            for r in parse_candidates(
                fixture["batch"], Correction(c, "C", s.id, "correction-1")
            )
        }
        if small
        else {}
    )
    with db.transaction(), db.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (c,))
        if cur.execute("SELECT 1 FROM incidents WHERE contest=%s", (c,)).fetchone():
            return
        for p in sorted(s.contest.problems):
            rule = {
                "A": "Return the parity of all data bits, excluding the framing bit.",
                "B": "Return the read pointer after all writes.",
                "C": "Pulse on the final clock of each 101 sequence.",
                "D": "Count rising edges after reset.",
                "E": "Minimize total wire length.",
                "F": "Serve requests in arrival order.",
            }[p]
            cur.execute("INSERT INTO statements VALUES (%s,%s,1,%s,%s)", (c, p, rule, p == "C"))
        cur.execute(
            "INSERT INTO statements VALUES (%s,'C',2,%s,false)",
            (
                c,
                "Emit a pulse on the final clock of every occurrence of 101, including overlaps. Start with an empty history.",
            ),
        )

        def incident(
            key: str,
            p: str,
            v: int,
            title: str,
            body: str,
            severity: str,
            status: str,
            reports: list[str],
            minute: int,
        ) -> None:
            cur.execute(
                "INSERT INTO incidents VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    c,
                    key,
                    p,
                    v,
                    title,
                    body,
                    severity,
                    status,
                    start + timedelta(minutes=minute),
                ),
            )
            for i, report in enumerate(reports):
                rid = f"{key}-{i + 1}"
                cur.execute(
                    "INSERT INTO complaints VALUES (%s,%s,%s,%s,%s,%s)",
                    (
                        c,
                        rid,
                        players[i % len(players)],
                        p,
                        start + timedelta(minutes=minute - 6 + i),
                        report,
                    ),
                )
                cur.execute("INSERT INTO links VALUES (%s,%s,%s,%s)", (c, key, rid, p))

        incident(
            "inc-001",
            "C",
            2,
            "Overlapping detector",
            "The detector misses the second pulse in 10101. Clock 3 ends the first match and starts the next. The capture shows where the outputs diverge but cannot establish the internal cause.",
            "High",
            "Investigating",
            [
                "I get two pulses for 10101. The sample checker only shows one.",
                "Can the last bit of a match start the next match?",
                "The second 101 ends at clock five, but the output stays low.",
            ],
            55,
        )
        incident(
            "inc-002",
            "A",
            1,
            "Framing bit in parity sample",
            "A report questions the sample width. The raw input capture has not been supplied.",
            "Medium",
            "Needs evidence",
            ["Does the parity sample include the framing bit?"],
            36,
        )
        incident(
            "inc-003",
            "C",
            1,
            "Overlap rule in version 1",
            "The original text permits both reset and overlap interpretations. Clarification is required before a trial.",
            "Low",
            "Clarification",
            ["Version 1 does not say whether to reset after each hit."],
            32,
        )
        for key in ["inc-001", "inc-003"]:
            t = fixture["trace"]
            cur.execute(
                "INSERT INTO traces VALUES (%s,%s,%s,%s,%s,%s)",
                (c, key, t["bits"], t["observed"], t["pattern"], "problem-c.json / trace"),
            )
        for version, label in [
            ("correction-1", "Complete correction"),
            ("partial", "Incomplete coverage"),
            ("duplicate", "Duplicate candidate"),
            ("stale", "Stale snapshot"),
            ("identical", "Identical verdicts"),
            ("ambiguous", "Ambiguous statement"),
        ]:
            base = old if version == "stale" else s
            key = "inc-003" if version == "ambiguous" else "inc-001"
            cur.execute(
                "INSERT INTO proposals VALUES (%s,%s,%s,'C',%s,%s)",
                (c, version, key, base.id, label),
            )
            rows = []
            for sid, a in sorted(base.attempts.items()):
                if a.problem != "C":
                    continue
                orig = base.selected[sid]
                value = orig.verdict.value
                if version != "identical":
                    if small:
                        value = corrections[sid]
                    elif int(sid[1:]) % 13 == 0 or a.participant in players[-2:]:
                        value = "AC" if value == "WA" else "WA"
                rows.append((sid, orig.ref.revision, value))
            if version == "partial":
                rows.pop()
            if version == "duplicate":
                rows.append(rows[-1])
            cur.executemany(
                "INSERT INTO candidates VALUES (%s,%s,%s,%s,%s,%s,%s)",
                [(c, version, i, base.id, *r) for i, r in enumerate(rows, 1)],
            )


def sprint() -> dict[str, Any]:
    fixture = json.loads((ROOT / "fixtures/problem-c.json").read_text())
    return dict(
        source="synthetic-v1",
        title="Logic Sprint",
        minutes=60,
        observed="2026-01-01T01:00:00Z",
        problems={p: TITLES[p] for p in "AC"},
        snapshot=fixture["snapshot"],
    )


def seed(db: psycopg.Connection) -> None:
    fixture = json.loads((ROOT / "fixtures/problem-c.json").read_text())
    reference = sprint()
    for data in [reference, regional()]:
        old = ingest(db, {**data, "snapshot": {**data["snapshot"], "epoch": 0}})
        current = ingest(db, data)
        cases(db, current, old, fixture)
    ingest(db, json.loads((ROOT / "integrations/rtl-judge/empty.json").read_text()))
    for i, row in enumerate(json.loads((ROOT / "fixtures/boundaries.json").read_text())):
        if "error" in row:
            continue
        cid = f"boundary-{i}"
        ingest(
            db,
            {
                **reference,
                "title": row["name"].title(),
                "snapshot": dict(
                    contest=cid,
                    epoch=1,
                    start=reference["snapshot"]["start"],
                    participants=["Byte"],
                    problems=["A", "C"],
                    attempts=[
                        [cid, str(j), "Byte", "A", t, "s"] for j, t in enumerate(row["times_s"])
                    ],
                    revisions=[
                        [cid, str(j), 1, f"event-{j}", v] for j, v in enumerate(row["states"])
                    ],
                ),
            },
        )


if __name__ == "__main__":
    with psycopg.connect(dsn(), autocommit=True) as conn:
        seed(conn)
    print("Synthetic snapshots loaded")
