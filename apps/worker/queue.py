"""Database-time leases. Callers own short transactions around each operation."""

import os
import random

from psycopg.types.json import Jsonb

from apps.api.store import Record, Store, uid

LEASE = int(os.getenv("CONTESTOPS_LEASE", "60"))
BEAT = int(os.getenv("CONTESTOPS_HEARTBEAT", "20"))
BUDGET = int(os.getenv("CONTESTOPS_ATTEMPTS", "4"))
BASE = float(os.getenv("CONTESTOPS_BACKOFF", "2"))
if not (0 < BEAT < LEASE and 1 <= BUDGET <= 16 and 0 <= BASE <= 60):
    raise ValueError("Invalid worker configuration")


class LostLease(Exception):
    pass


def enqueue(
    s: Store,
    c: str,
    actor: str,
    kind: str,
    resource: str,
    case: Record | None = None,
    snapshot: str | None = None,
) -> str:
    job = uid()
    case = case or {}
    s.execute(
        """INSERT INTO jobs(contest,id,actor,kind,resource,case_id,version,snapshot,budget,priority)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        c,
        job,
        actor,
        kind,
        resource,
        case.get("id"),
        case.get("version"),
        snapshot,
        BUDGET,
        5 if kind in ("notification", "simulation", "import") else 2,
    )
    return job


def notify(
    s: Store, c: str, actor: str, recipient: str, message: str, case_id: str | None = None
) -> None:
    event = uid()
    job = enqueue(s, c, actor, "notification", event)
    s.execute(
        "INSERT INTO outbox(contest,event,recipient,message,job,case_id) VALUES(%s,%s,%s,%s,%s,%s)",
        c,
        event,
        recipient,
        message,
        job,
        case_id,
    )


def end(
    s: Store,
    j: Record,
    state: str,
    reason: str | None = None,
    output: Record | None = None,
    *,
    expired: bool = False,
) -> None:
    delay = 0.0
    if state == "Retry waiting":
        if j["attempts"] >= j["budget"]:
            state = "Failed"
        else:
            delay = min(120, BASE * 2 ** min(10, j["attempts"] - 1)) * random.uniform(0.8, 1.2)
    changed = s.find(
        """UPDATE jobs SET state=%s,failure=%s,output=%s,token=NULL,lease=NULL,
        scheduled=clock_timestamp()+%s*interval '1 second',
        finished=CASE WHEN %s THEN NULL ELSE clock_timestamp() END
        WHERE contest=%s AND id=%s AND state='Leased' AND token=%s
        AND (lease<=clock_timestamp())=%s RETURNING id""",
        state,
        reason,
        Jsonb(output) if output is not None else None,
        delay,
        state == "Retry waiting",
        j["contest"],
        j["id"],
        j["token"],
        expired,
    )
    if not changed:
        raise LostLease
    s.execute(
        """UPDATE job_attempts SET ended=clock_timestamp(),outcome=%s
        WHERE contest=%s AND job=%s AND attempt=%s""",
        state,
        j["contest"],
        j["id"],
        j["attempts"],
    )


def claim(s: Store, worker: str) -> Record:
    for old in s.all("""SELECT * FROM jobs WHERE state='Leased' AND lease<=clock_timestamp()
        ORDER BY lease LIMIT 8 FOR UPDATE SKIP LOCKED"""):
        end(s, old, "Retry waiting", "Lease expired", expired=True)
    j = s.find(
        """WITH due AS (
        SELECT contest,id FROM jobs WHERE state IN ('Ready','Retry waiting') AND scheduled<=clock_timestamp()
        ORDER BY priority + floor(extract(epoch FROM now()-created)/30) DESC,created,id
        LIMIT 1 FOR UPDATE SKIP LOCKED)
        UPDATE jobs j SET state='Leased',attempts=attempts+1,token=%s,heartbeat=clock_timestamp(),
        lease=clock_timestamp()+%s*interval '1 second',failure=NULL
        FROM due WHERE (j.contest,j.id)=(due.contest,due.id) RETURNING j.*""",
        uid(),
        LEASE,
    )
    if j:
        s.execute(
            "INSERT INTO job_attempts(contest,job,attempt,worker) VALUES(%s,%s,%s,%s)",
            j["contest"],
            j["id"],
            j["attempts"],
            worker,
        )
    return j


def heartbeat(s: Store, j: Record) -> bool:
    return bool(
        s.find(
            """UPDATE jobs SET heartbeat=clock_timestamp(),lease=clock_timestamp()+%s*interval '1 second'
        WHERE contest=%s AND id=%s AND state='Leased' AND token=%s AND lease>clock_timestamp() RETURNING id""",
            LEASE,
            j["contest"],
            j["id"],
            j["token"],
        )
    )


def guard(s: Store, j: Record) -> None:
    if not s.find(
        """SELECT id FROM jobs WHERE contest=%s AND id=%s AND state='Leased'
        AND token=%s AND lease>clock_timestamp() FOR UPDATE""",
        j["contest"],
        j["id"],
        j["token"],
    ):
        raise LostLease
