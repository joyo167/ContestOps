import json
from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter
from typing import TypedDict

from packages.domain import traces
from packages.domain.models import Verdict, require
from packages.domain.scoring import Board, score
from packages.domain.simulation import (
    Candidate,
    Correction,
    Impact,
    Simulation,
    compare_boards,
    simulate,
)
from packages.domain.snapshot import Snapshot

from . import schemas as m
from .repository import Fault, Repository, first


def overview(repo: Repository, meta: m.Contest) -> m.Overview:
    problems = repo.problems(meta)
    attempts = sum(p.attempts for p in problems)
    accepted = sum(p.accepted for p in problems)
    return m.Overview(
        contest=meta,
        problems=problems,
        incidents=repo.incidents(meta),
        activity=repo.activity(meta),
        complaints=len(repo.reports(meta.contest)),
        submissions=attempts,
        accepted=accepted,
        wrong=attempts - accepted,
    )


def evidence(repo: Repository, meta: m.Contest, key: str) -> m.Evidence:
    c = meta.contest
    case = first([i for i in repo.incidents(meta) if i.incident == key])
    capture = repo.capture(c, key)
    trace = None
    if capture:
        t = traces.compare(
            capture["bits"],
            capture["observed_bits"],
            statement_version=str(case.version),
            policy=traces.Overlap.UNSPECIFIED if case.ambiguous else traces.Overlap.REQUIRED,
            pattern=capture["pattern"],
        )
        trace = m.Trace(
            bits=t.bits,
            pattern=t.pattern,
            windows=[m.Window(start=a, end=b) for a, b in t.windows],
            observed=t.observed,
            expected=t.expected,
            first_divergence=t.first_divergence,
            source=capture["source"],
            ambiguous=t.clarification_required,
        )
    attempts = [a for a in repo.submissions(meta) if a.problem == case.problem]
    ids = {a.attempt for a in attempts}
    proposals = []
    for row in repo.batches(c, key):
        counts = Counter(r["attempt"] for r in row["candidates"])
        missing = sorted(ids - counts.keys())
        duplicates = sorted(k for k, v in counts.items() if v > 1)
        reason = None
        if row["snapshot"] != meta.snapshot:
            reason = "stale_snapshot"
        elif not trace:
            reason = "missing_evidence"
        elif case.ambiguous:
            reason = "ambiguous_statement"
        elif duplicates:
            reason = "duplicate_candidate"
        elif missing:
            reason = "missing_candidate"
        elif counts.keys() - ids:
            reason = "outside_scope"
        proposals.append(
            m.Proposal(**row, missing=missing, duplicates=duplicates, blocked=reason)
        )
    return m.Evidence(
        case=case,
        snapshot=meta,
        trace=trace,
        attempts=attempts,
        complaints=[r for r in repo.reports(c) if key in r.incidents],
        proposals=proposals,
    )


def project(board: Board) -> dict[str, m.Row]:
    pairs: dict[str, list[m.Pair]] = defaultdict(list)
    for (player, p), v in sorted(board.pairs.items()):
        pairs[player].append(
            m.Pair(
                problem=p,
                accepted_us=v.accepted_us,
                first_ac=v.first_ac.attempt if v.first_ac else None,
                charged=sorted(r.attempt for r in v.charged),
                penalty=v.penalty,
            )
        )
    return {
        e.participant: m.Row(
            participant=e.participant,
            rank=e.rank,
            solved=e.solved,
            penalty=e.penalty,
            pairs=pairs[e.participant],
        )
        for e in board.entries
    }


def standings(repo: Repository, meta: m.Contest, proposal: str | None) -> list[m.Row]:
    if proposal:
        return sorted(
            [d.trial for d in repo.result(meta, proposal).changes if d.trial],
            key=lambda r: r.rank,
        )
    return list(project(score(repo.freeze(meta))).values())


def preview(repo: Repository, meta: m.Contest, key: str, request: m.Preview) -> m.Result:
    require(request.snapshot == meta.snapshot, "stale_snapshot")
    ev = evidence(repo, meta, key)
    batch = first([p for p in ev.proposals if p.proposal == request.proposal])
    if batch.blocked:
        raise Fault(
            409 if batch.blocked == "stale_snapshot" else 422,
            batch.blocked,
            batch.blocked.replace("_", " ").capitalize() + ". No impact calculated.",
        )
    snap = repo.freeze(meta)
    scope = Correction(meta.contest, batch.problem, batch.snapshot, batch.proposal)
    candidates = []
    for r in batch.candidates:
        ref = snap.selected[r.attempt].ref
        require(ref.revision == r.revision, "wrong_revision")
        candidates.append(Candidate(scope, ref, Verdict(r.verdict)))
    run = simulate(snap, scope, candidates)
    result = m.Result(
        snapshot=snap.id,
        proposal=batch.proposal,
        **comparison(run.original, run.trial, run.impact),
    )
    repo.save(meta.contest, result)
    return result


class Projection(TypedDict):
    changes: list[m.Change]
    impact: m.Impact


def comparison(original: Board, trial: Board, i: Impact) -> Projection:
    before, after = project(original), project(trial)
    changes = [
        m.Change(
            participant=d.participant,
            original=before.get(d.participant),
            trial=after.get(d.participant),
            movement=d.movement,
            penalty_change=d.penalty_change,
            kind="Direct"
            if d.participant in i.direct
            else "Indirect"
            if d.participant in i.indirect
            else "Unchanged",
        )
        for d in i.differences
    ]
    impact = m.Impact(
        changed_verdicts=sorted(i.changed_verdicts),
        changed_scores=i.changed_scores,
        changed_ranks=i.changed_ranks,
        direct=sorted(i.direct),
        indirect=sorted(i.indirect),
        entrants=sorted(i.entrants),
        departures=sorted(i.departures),
        top_entered=sorted(i.top_entered),
        top_left=sorted(i.top_left),
    )
    return {"changes": changes, "impact": impact}


def hypothetical(snap: Snapshot, case: m.Incident, data: m.ScenarioInput) -> Simulation:
    require(data.snapshot == snap.id, "stale_snapshot")
    require(data.contest == snap.contest.id, "foreign_contest")
    require(data.incident == case.incident and data.problem == case.problem, "outside_scope")
    edits: dict[str, Verdict] = {}
    for edit in data.overrides:
        sid = edit.attempt
        require(sid not in edits, "duplicate_override")
        require(
            sid in snap.attempts and snap.attempts[sid].problem == case.problem, "outside_scope"
        )
        ref = snap.selected[sid].ref
        require((edit.revision, edit.event) == (ref.revision, ref.source), "wrong_revision")
        edits[sid] = Verdict(edit.verdict)

    # The snapshot fingerprint pins all source references. Request order and names are cosmetic.
    inputs = [
        snap.contest.id,
        snap.id,
        case.incident,
        case.problem,
        sorted((sid, verdict.value) for sid, verdict in edits.items()),
    ]
    version = "custom-" + sha256(json.dumps(inputs, separators=(",", ":")).encode()).hexdigest()
    scope = Correction(snap.contest.id, case.problem, snap.id, version)
    affected = scope.affected(snap)
    require(bool(affected) and len(affected) == case.affected, "missing_baseline")
    # Only this transient path may fill unedited candidates from the selected evidence.
    candidates = [
        Candidate(scope, snap.selected[sid].ref, edits.get(sid, snap.selected[sid].verdict))
        for sid in sorted(affected)
    ]
    return simulate(snap, scope, candidates)


def scenario(
    repo: Repository, meta: m.Contest, key: str, request: m.ScenarioRequest
) -> m.ScenarioResult:
    require(request.snapshot == meta.snapshot, "stale_snapshot")
    case = first([i for i in repo.incidents(meta) if i.incident == key])
    if not case.trace or case.ambiguous:
        code = "missing_evidence" if not case.trace else "ambiguous_statement"
        raise Fault(422, code, "An unambiguous statement and trace are required.")
    snap = repo.freeze(meta)
    start = perf_counter()
    target = hypothetical(snap, case, request)
    original, impact = target.original, target.impact
    reference = None
    if request.reference is not None:
        source = hypothetical(snap, case, request.reference)
        reference = source.scope.proposal_version
        original = source.trial
        previous = {c.original.attempt: c.verdict for c in source.candidates}
        changed = frozenset(
            c.original.attempt
            for c in target.candidates
            if previous[c.original.attempt] != c.verdict
        )
        direct = frozenset(snap.attempts[sid].participant for sid in changed)
        impact = compare_boards(original, target.trial, changed, direct, 100)
    duration = (perf_counter() - start) * 1000
    result = m.ScenarioResult(
        snapshot=snap.id,
        scenario=target.scope.proposal_version,
        reference=reference,
        calculation_ms=duration,
        covered=len(target.affected),
        **comparison(original, target.trial, impact),
    )
    require(repo.contest(meta.contest).snapshot == snap.id, "stale_snapshot")
    return result
