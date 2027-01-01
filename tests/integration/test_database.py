import json
from dataclasses import astuple
from pathlib import Path

import psycopg
import pytest
from psycopg import sql

from apps.api.repository import Repository
from database.config import ROOT
from database.importer import ingest
from database.migrate import SQL, migrate
from packages.domain.models import ValidationError
from packages.domain.scoring import score


def test_changed_migration_and_rollback(repo: Repository, tmp_path: Path) -> None:
    first = tmp_path / "001_evidence.sql"
    first.write_text("SELECT 1")
    with repo.pool.connection() as db:
        with pytest.raises(ValueError, match="modified"):
            migrate(db, tmp_path)
        first.write_bytes((SQL / first.name).read_bytes())
        second = tmp_path / "002_bind_evidence.sql"
        second.write_bytes((SQL / second.name).read_bytes())
        third = tmp_path / "003_operations.sql"
        third.write_bytes((SQL / third.name).read_bytes())
        fourth = tmp_path / "004_review_integrity.sql"
        fourth.write_bytes((SQL / fourth.name).read_bytes())
        (tmp_path / "005_monitor.sql").write_bytes((SQL / "005_monitor.sql").read_bytes())
        (tmp_path / "006_routing.sql").write_bytes((SQL / "006_routing.sql").read_bytes())
        (tmp_path / "007_failure.sql").write_text("CREATE TABLE partial(i int); SELECT 1/0")
        with pytest.raises(RuntimeError, match="007_failure"):
            migrate(db, tmp_path)
        assert db.execute("SELECT to_regclass('partial')").fetchone() == (None,)
        assert migrate(db) == []


def test_imports(repo: Repository) -> None:
    batch = json.loads((ROOT / "integrations/rtl-judge/empty.json").read_text())
    with repo.pool.connection() as db:
        first = ingest(db, batch)
        assert ingest(db, batch) == first
        with pytest.raises(ValidationError, match="conflicting_import"):
            ingest(db, {**batch, "title": "Changed"})
        with pytest.raises(ValidationError, match="invalid_envelope"):
            ingest(db, {**batch, "extra": True})
        snapshot = batch["snapshot"]
        snapshot.update(contest="ties", participants=["Å", "Z", "a"], attempts=[], revisions=[])
        for i, player in enumerate(snapshot["participants"]):
            for n in range(2):
                sid = f"s{i}-{n}"
                snapshot["attempts"].append(["ties", sid, player, "A", n, "us"])
                snapshot["revisions"].append(["ties", sid, 1, sid, "AC"])
        batch["observed"] = "2026-01-01T00:00:01Z"
        before = ingest(db, batch)
        snapshot["epoch"] = 2
        snapshot["revisions"][0][-1] = "WA"
        with pytest.raises(ValidationError, match="conflicting_revision"):
            ingest(db, batch)
        snapshot["revisions"][0][-1] = "AC"
        snapshot["revisions"].append(["ties", "s0-0", 2, "later", "WA"])
        ingest(db, batch)
        assert db.execute(
            "SELECT revision FROM members WHERE contest='ties' AND snapshot=%s AND attempt='s0-0'",
            (before.id,),
        ).fetchone() == (1,)
        snapshot["attempts"][0][0] = "practice"
        with pytest.raises(ValidationError, match="foreign_contest"):
            ingest(db, batch)
        rows = db.execute(
            sql.SQL((ROOT / "database/queries/reconcile.sql").read_text()),
            (None, "ties", before.id),
        ).fetchall()
        assert rows == [astuple(e) for e in score(before).entries]
        assert [r[0] for r in rows] == ["Z", "a", "Å"]


def test_isolation(repo: Repository) -> None:
    with repo.pool.connection() as db:
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            db.execute("INSERT INTO links VALUES ('practice','inc-001','inc-001-1','A')")
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("UPDATE revisions SET verdict='WA' WHERE contest='synthetic-1'")
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("DELETE FROM members WHERE contest='synthetic-1'")
        with pytest.raises(psycopg.errors.UniqueViolation), db.transaction():
            db.execute("INSERT INTO participants VALUES ('practice','rollback')")
            db.execute("INSERT INTO participants VALUES ('practice','rollback')")
        assert not db.execute(
            "SELECT 1 FROM participants WHERE participant='rollback'"
        ).fetchall()


@pytest.mark.parametrize(
    "contest", ["synthetic-1", "regional", "boundary-0", "boundary-1", "boundary-3", "practice"]
)
def test_sql_parity(repo: Repository, contest: str) -> None:
    meta = repo.contest(contest)
    board = score(repo.freeze(meta))
    query = sql.SQL((ROOT / "database/queries/reconcile.sql").read_text())
    with repo.pool.connection() as db:
        assert db.execute(query, (None, contest, meta.snapshot)).fetchall() == [
            astuple(e) for e in board.entries
        ]
        if contest.startswith("boundary"):
            assert (
                board.entries[0].penalty
                == {"boundary-0": 30, "boundary-1": 10, "boundary-3": 20}[contest]
            )
        if contest == "practice":
            assert not board.entries
        if contest not in ("synthetic-1", "regional"):
            return
        result = repo.result(meta, "correction-1")
        trial = sorted((d.trial for d in result.changes if d.trial), key=lambda r: r.rank)
        assert db.execute(query, (result.proposal, contest, meta.snapshot)).fetchall() == [
            (r.participant, r.rank, r.solved, r.penalty) for r in trial
        ]
        if contest == "regional":
            assert (
                result.impact.indirect and result.impact.entrants and result.impact.departures
            )
            assert len(repo.history(contest, "r0047")) == 2
        else:
            assert len(repo.submissions(meta)) == 7
            assert board.entries[0].participant == "Ben"
            assert trial[0].participant == "Ada" and trial[0].penalty == 30


def test_candidate_and_result_binding(repo: Repository) -> None:
    meta = repo.contest("synthetic-1")
    with repo.pool.connection() as db:
        for version, attempt in [("correction-1", "s4"), ("partial", "s1")]:
            with pytest.raises(psycopg.errors.CheckViolation):
                db.execute(
                    "INSERT INTO candidates VALUES ('synthetic-1',%s,90,%s,%s,1,'AC')",
                    (version, meta.snapshot, attempt),
                )
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("""INSERT INTO runs(contest,proposal,engine,result)
            SELECT contest,'partial',engine,result FROM runs WHERE contest='synthetic-1' AND proposal='correction-1'""")
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            db.execute("""INSERT INTO runs(contest,proposal,engine,result)
            VALUES ('synthetic-1','partial','test','{"snapshot":"other","proposal":"partial"}')""")
