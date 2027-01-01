from collections import Counter
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request

from . import schemas as m
from . import service
from .repository import Fault, Repository, first

router = APIRouter(
    prefix="/api/v1", responses={n: {"model": m.Error} for n in (404, 409, 422, 503, 500)}
)


def demo(contest: str) -> bool:
    return contest in {"synthetic-1", "practice", "regional"} or (
        contest.startswith("boundary-") and contest[9:].isdigit()
    )


def repository(request: Request) -> Repository:
    if "contest" in request.path_params and not demo(request.path_params["contest"]):
        raise Fault(404, "not_found", "Unknown demo contest.")
    return Repository(request.app.state.pool)


Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
Search = Annotated[str, Query(max_length=100)]
Repo = Annotated[Repository, Depends(repository)]


def load(repo: Repo, contest: str) -> m.Contest:
    return repo.contest(contest)


Meta = Annotated[m.Contest, Depends(load)]


@router.get("/health")
def health() -> m.Health:
    return m.Health(status="ok")


@router.get("/ready")
def ready(repo: Repo) -> m.Health:
    repo.rows("SELECT 1 FROM snapshots LIMIT 1")
    return m.Health(status="ready")


@router.get("/contests")
def contests(repo: Repo) -> list[m.Contest]:
    return [c for c in repo.contests() if demo(c.contest)]


base = "/contests/{contest}"


@router.get(base)
def detail(meta: Meta) -> m.Contest:
    return meta


@router.get(base + "/overview")
def overview(repo: Repo, meta: Meta) -> m.Overview:
    return service.overview(repo, meta)


@router.get(base + "/snapshot")
def snapshot(meta: Meta) -> m.SnapshotInfo:
    return meta


@router.get(base + "/problems")
def problems(repo: Repo, meta: Meta) -> list[m.Problem]:
    return repo.problems(meta)


@router.get(base + "/problems/{problem}/statements")
def statements(repo: Repo, contest: str, problem: str) -> list[m.Statement]:
    return repo.statements(contest, problem)


@router.get(base + "/submissions")
def submissions(
    repo: Repo,
    meta: Meta,
    participant: str | None = None,
    problem: str | None = None,
    offset: Offset = 0,
    limit: Limit = 25,
) -> m.Page[m.Submission]:
    rows = [
        s
        for s in repo.submissions(meta)
        if (not participant or participant == s.participant)
        and (not problem or s.problem == problem)
    ]
    return m.Page(total=len(rows), items=rows[offset : offset + limit])


@router.get(base + "/submissions/{attempt}/revisions")
def revisions(repo: Repo, contest: str, attempt: str) -> list[m.Revision]:
    return repo.history(contest, attempt)


@router.get(base + "/incidents")
def incidents(
    repo: Repo,
    meta: Meta,
    q: Search = "",
    problem: str = "",
    severity: Literal["High", "Medium", "Low"] | None = None,
    status: Literal["Investigating", "Needs evidence", "Clarification"] | None = None,
    offset: Offset = 0,
    limit: Limit = 25,
) -> m.Page[m.Incident]:
    rows = [
        i
        for i in repo.incidents(meta)
        if (not severity or i.severity == severity)
        and (not status or i.status == status)
        and (not problem or i.problem == problem)
        and q.casefold() in f"{i.incident} {i.title} {i.narrative}".casefold()
    ]
    return m.Page(total=len(rows), items=rows[offset : offset + limit])


@router.get(base + "/complaints")
def complaints(
    repo: Repo,
    meta: Meta,
    q: Search = "",
    problem: str = "",
    offset: Offset = 0,
    limit: Limit = 25,
) -> m.Reports:
    all_rows = repo.reports(meta.contest)
    rows = [
        r
        for r in all_rows
        if (not problem or problem == r.problem)
        and q.casefold() in f"{r.body} {r.participant} {r.complaint}".casefold()
    ]
    return m.Reports(
        total=len(rows),
        counts=dict(Counter(r.problem for r in all_rows)),
        reporters=len({r.participant for r in rows}),
        items=rows[offset : offset + limit],
    )


case = base + "/incidents/{incident}"


def inspect_case(repo: Repo, meta: Meta, incident: str) -> m.Evidence:
    return service.evidence(repo, meta, incident)


Evidence = Annotated[m.Evidence, Depends(inspect_case)]


@router.get(case)
def incident_detail(ev: Evidence) -> m.Incident:
    return ev.case


@router.get(case + "/complaints")
def linked(ev: Evidence) -> list[m.Complaint]:
    return ev.complaints


@router.get(case + "/evidence")
def evidence(ev: Evidence) -> m.Evidence:
    return ev


@router.get(case + "/trace")
def trace(ev: Evidence) -> m.Trace:
    if not ev.trace:
        raise Fault(409, "missing_evidence", "Trace unavailable.")
    return ev.trace


@router.post(case + "/simulations")
def preview(repo: Repo, meta: Meta, incident: str, request: m.Preview) -> m.Result:
    return service.preview(repo, meta, incident, request)


@router.post(case + "/scenarios")
def scenario(
    repo: Repo, meta: Meta, incident: str, request: m.ScenarioRequest
) -> m.ScenarioResult:
    return service.scenario(repo, meta, incident, request)


@router.get(base + "/simulations/{proposal}")
def result(repo: Repo, meta: Meta, proposal: str) -> m.Result:
    return repo.result(meta, proposal)


@router.get(base + "/simulations/{proposal}/impact")
def impact(repo: Repo, meta: Meta, proposal: str) -> m.Impact:
    return repo.result(meta, proposal).impact


@router.get(base + "/standings")
def standings(
    repo: Repo,
    meta: Meta,
    proposal: str | None = None,
    q: Search = "",
    offset: Offset = 0,
    limit: Limit = 25,
) -> m.Board:
    rows = [
        r
        for r in service.standings(repo, meta, proposal)
        if q.casefold() in r.participant.casefold()
    ]
    return m.Board(
        total=len(rows),
        snapshot=meta.snapshot,
        proposal=proposal,
        items=rows[offset : offset + limit],
    )


@router.get(base + "/standings/{participant}")
def participant_score(
    repo: Repo, meta: Meta, participant: str, proposal: str | None = None
) -> m.Row:
    return first(
        [r for r in service.standings(repo, meta, proposal) if r.participant == participant]
    )
