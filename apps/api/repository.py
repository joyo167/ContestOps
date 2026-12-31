"""Bulk projections for the local console. Connections never span a domain calculation."""

from typing import Any, LiteralString

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from packages.contracts.inputs import parse_snapshot
from packages.domain.models import require
from packages.domain.snapshot import Snapshot

from . import schemas as m


class Fault(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message
        super().__init__(message)


def first[T](rows: list[T]) -> T:
    if not rows:
        raise Fault(404, "not_found", "No matching resource in this contest.")
    return rows[0]


CATALOG = """SELECT c.*,s.snapshot,s.epoch,s.policy,i.observed,i.source,
 (SELECT count(*) FROM participants AS p WHERE p.contest=c.contest) participants
 FROM contests c JOIN snapshots s USING(contest) JOIN imports i USING(contest,epoch)
 WHERE epoch=(SELECT max(epoch) FROM snapshots x WHERE x.contest=c.contest)"""
SUBMISSIONS = """SELECT a.attempt,a.participant,a.problem,a.elapsed_us,r.revision,r.verdict,r.event
 FROM members m JOIN attempts a USING(contest,attempt) JOIN revisions r USING(contest,attempt,revision)
 WHERE m.contest=%s AND m.snapshot=%s"""
INCIDENTS = """SELECT i.*,s.rule,s.ambiguous,t.incident IS NOT NULL AS trace,
 coalesce(l.n,0) complaints,coalesce(a.n,0) affected
 FROM incidents i JOIN statements s USING(contest,problem,version)
 LEFT JOIN traces t USING(contest,incident)
 LEFT JOIN (SELECT contest,incident,count(*) n FROM links GROUP BY contest,incident) l USING(contest,incident)
 LEFT JOIN (SELECT contest,problem,count(*) n FROM members JOIN attempts USING(contest,attempt) WHERE contest=%s AND snapshot=%s GROUP BY contest,problem) a USING(contest,problem)
 WHERE i.contest=%s ORDER BY updated DESC,incident"""
REPORTS = """SELECT c.*, ARRAY(SELECT incident FROM links l WHERE (l.contest,l.complaint)=(c.contest,c.complaint) ORDER BY incident) AS incidents
 FROM complaints c WHERE contest=%s ORDER BY reported DESC,complaint"""


class Repository:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    def rows(self, query: LiteralString, *args: object) -> list[dict[str, Any]]:
        with self.pool.connection() as db, db.cursor(row_factory=dict_row) as cur:
            return cur.execute(query, args).fetchall()

    def contests(self) -> list[m.Contest]:
        return [
            m.Contest(**r)
            for r in self.rows(
                CATALOG
                + " ORDER BY (c.contest='synthetic-1') DESC, participants DESC,c.contest"
            )
        ]

    def contest(self, c: str) -> m.Contest:
        return m.Contest(**first(self.rows(CATALOG + " AND c.contest=%s", c)))

    def statements(self, c: str, p: str) -> list[m.Statement]:
        rows = self.rows(
            "SELECT * FROM statements WHERE contest=%s AND problem=%s ORDER BY version", c, p
        )
        first(rows)
        return [m.Statement(**r) for r in rows]

    def problems(self, meta: m.Contest) -> list[m.Problem]:
        data = self.rows(
            "WITH selected AS ("
            + SUBMISSIONS
            + """)
        SELECT p.problem,p.title,count(attempt) attempts,count(*) FILTER (WHERE verdict='AC') accepted
        FROM problems p LEFT JOIN selected USING(problem) WHERE p.contest=%s
        GROUP BY p.problem,p.title ORDER BY p.problem""",
            meta.contest,
            meta.snapshot,
            meta.contest,
        )
        return [m.Problem(**r) for r in data]

    def activity(self, meta: m.Contest) -> list[m.Bucket]:
        data = self.rows(
            "WITH selected AS ("
            + SUBMISSIONS
            + """)
        SELECT least(elapsed_us*12/60000000/%s,11) ::int AS bucket,
        count(*) FILTER (WHERE verdict='AC') accepted,count(*) FILTER (WHERE verdict='WA') wrong
        FROM selected GROUP BY bucket""",
            meta.contest,
            meta.snapshot,
            meta.minutes,
        )
        buckets = {r["bucket"]: r for r in data}
        return [
            m.Bucket(minute=i * meta.minutes // 12, **buckets.get(i, dict(accepted=0, wrong=0)))
            for i in range(12)
        ]

    def incidents(self, meta: m.Contest) -> list[m.Incident]:
        return [
            m.Incident(**r)
            for r in self.rows(INCIDENTS, meta.contest, meta.snapshot, meta.contest)
        ]

    def reports(self, c: str) -> list[m.Complaint]:
        return [m.Complaint(**r) for r in self.rows(REPORTS, c)]

    def submissions(self, meta: m.Contest) -> list[m.Submission]:
        return [
            m.Submission(**r)
            for r in self.rows(
                SUBMISSIONS + " ORDER BY elapsed_us,attempt", meta.contest, meta.snapshot
            )
        ]

    def history(self, c: str, sid: str) -> list[m.Revision]:
        rows = self.rows(
            "SELECT * FROM revisions WHERE contest=%s AND attempt=%s ORDER BY revision", c, sid
        )
        first(rows)
        return [m.Revision(**r) for r in rows]

    def freeze(self, meta: m.Contest) -> Snapshot:
        c = meta.contest
        players = self.rows("SELECT participant FROM participants WHERE contest=%s", c)
        problems = self.rows("SELECT problem FROM problems WHERE contest=%s", c)
        attempts = self.submissions(meta)
        history = self.rows(
            """SELECT r.* FROM members m JOIN revisions r USING(contest,attempt)
         WHERE m.contest=%s AND m.snapshot=%s AND r.revision<=m.revision""",
            c,
            meta.snapshot,
        )
        s = parse_snapshot(
            dict(
                contest=c,
                epoch=meta.epoch,
                start=meta.starts.isoformat(),
                participants=[r["participant"] for r in players],
                problems=[r["problem"] for r in problems],
                attempts=[
                    [c, a.attempt, a.participant, a.problem, a.elapsed_us, "us"]
                    for a in attempts
                ],
                revisions=[
                    [c, r["attempt"], r["revision"], r["event"], r["verdict"]] for r in history
                ],
            )
        )
        require(s.id == meta.snapshot, "snapshot_integrity")
        return s

    def capture(self, c: str, key: str) -> dict[str, Any] | None:
        rows = self.rows("SELECT * FROM traces WHERE contest=%s AND incident=%s", c, key)
        return rows[0] if rows else None

    def batches(self, c: str, key: str) -> list[dict[str, Any]]:
        return self.rows(
            """SELECT p.*,r.proposal IS NOT NULL available,
        coalesce(jsonb_agg(jsonb_build_object('attempt',a.attempt,'revision',a.revision,'verdict',a.verdict)
        ORDER BY line) FILTER (WHERE a.attempt IS NOT NULL),'[]') candidates
        FROM proposals p LEFT JOIN candidates a USING(contest,proposal) LEFT JOIN runs r USING(contest,proposal)
        WHERE p.contest=%s AND p.incident=%s GROUP BY p.contest,p.proposal,r.proposal ORDER BY p.proposal""",
            c,
            key,
        )

    def result(self, meta: m.Contest, version: str) -> m.Result:
        r = first(
            self.rows(
                "SELECT result FROM runs WHERE contest=%s AND proposal=%s",
                meta.contest,
                version,
            )
        )
        result = m.Result.model_validate(r["result"])
        require(result.proposal == version, "run_conflict")
        require(result.snapshot == meta.snapshot, "stale_snapshot")
        return result

    def save(self, c: str, result: m.Result) -> None:
        with self.pool.connection() as db, db.transaction():
            db.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (c,))
            row = db.execute(
                "SELECT snapshot FROM snapshots WHERE contest=%s ORDER BY epoch DESC LIMIT 1",
                (c,),
            ).fetchone()
            require(bool(row and row[0] == result.snapshot), "stale_snapshot")
            db.execute(
                "INSERT INTO runs(contest,proposal,engine,result) VALUES (%s,%s,'phase-1-v1',%s) ON CONFLICT DO NOTHING",
                (c, result.proposal, Jsonb(result.model_dump())),
            )
            existing = db.execute(
                "SELECT result FROM runs WHERE contest=%s AND proposal=%s", (c, result.proposal)
            ).fetchone()
            require(bool(existing and existing[0] == result.model_dump()), "run_conflict")
