from dataclasses import replace

from intelligence.detectors import detect, reference, scan
from intelligence.portfolio import group
from intelligence.windows import Window


def sequence(*counts: int | None) -> list[Window]:
    rows = reference()
    for i, wa in enumerate(counts, 7):
        n = 0 if wa is None else 50
        rows.append(
            replace(
                rows[6],
                start=i * 120,
                available=(i + 1) * 120 + 30,
                total=n,
                settled=n,
                wa=wa or 0,
                refs=(str(i),),
            )
        )
    return rows


def test_interrupted_recovery_and_renewed_spike() -> None:
    rows = sequence(0, None, 50, 48)
    assert scan(rows, "handbook")[0][-4:] == [
        "Recovering",
        "Insufficient",
        "Confirmed",
        "Confirmed",
    ]
    a, b, c = detect(rows)
    assert [s.state for s in (a, b, c)] == ["Confirmed", "Recovering", "Confirmed"]
    assert a.key == b.key == c.key and c.version == 3
    assert c.refs == ("9",) and c.available == rows[9].available and c.trigger == a.trigger


def test_repeated_interruptions_and_new_streak() -> None:
    rows = sequence(1, None, None, 2, None, 50, 48, 0, None, 1, 2, 50, 50, 50)
    result = detect(rows)
    assert [s.state for s in result] == [
        "Confirmed",
        "Recovering",
        "Recovering",
        "Confirmed",
        "Recovering",
        "Recovering",
        "Recovered",
    ]
    assert len({s.key for s in result}) == 1
    assert result[-1].transition == tuple(rows[16:18])
    assert result[-1].refs == ("16", "17")
    assert scan(rows, "handbook")[0][-3:] == ["Cooldown"] * 3


def test_late_recovery_changes_and_withdrawal() -> None:
    rows = sequence(0, 0)
    changed = replace(rows[7], version=2, available=1300, wa=50, refs=("late",))
    withdrawn = replace(rows[6], version=2, available=1400, wa=0, refs=("invalid",))
    restored = replace(rows[6], version=3, available=1500, refs=("valid",))
    out = detect([*rows, changed, withdrawn, restored])
    assert [s.state for s in out] == [
        "Confirmed",
        "Recovering",
        "Recovered",
        "Recovering",
        "Withdrawn",
        "Recovering",
    ]
    assert len({s.key for s in out}) == 1
    assert out[2].refs == ("7", "8") and out[3].corrections == (changed,)
    assert out[4].trigger == out[0].trigger and out[4].transition == (withdrawn,)
    assert out[4].refs == ("invalid",) and out[5].trigger[-1] == restored
    assert out == sorted(out, key=lambda x: x.available)


def test_overlapping_reports_and_wrong_answers() -> None:
    rows = sequence(45, 0, 0, 0)
    rows[6] = replace(rows[6], refs=("wa",))
    rows[7] = replace(rows[7], reports=12, refs=("reports",))
    rows[8] = replace(rows[8], reports=11)
    grouped = group(detect(rows) + detect(rows, "complaints"))
    assert [a.state for a in grouped] == [
        "Confirmed",
        "Confirmed",
        "Confirmed",
        "Recovering",
        "Recovered",
    ]
    assert grouped[1].refs == ("wa", "reports")
    assert [x.state for x in grouped[2].contributors] == ["Recovering", "Confirmed"]
    assert grouped[2].detector == "complaints"
    assert [x.state for x in grouped[3].contributors] == ["Recovered", "Recovering"]
    assert len({s.key for s in grouped}) == 1


def test_leader_retraction_and_late_reopening() -> None:
    a = replace(detect(reference())[0], refs=("a",))
    b = replace(
        a,
        key="reports",
        detector="complaints",
        explanation="Reports",
        refs=("b",),
        available=900,
    )
    changes = [
        a,
        b,
        b,
        replace(a, state="Withdrawn", version=2, available=960, refs=("late",)),
        replace(b, state="Recovered", version=2, available=990),
        replace(b, state="Withdrawn", version=3, available=1100),
        replace(a, version=3, available=1200),
    ]
    revisions = group(changes)
    assert [s.state for s in revisions] == [
        "Confirmed",
        "Confirmed",
        "Confirmed",
        "Recovered",
        "Withdrawn",
        "Confirmed",
    ]
    assert [s.version for s in revisions] == list(range(1, 7))
    assert all(s.key == a.key for s in revisions)
    assert revisions[2].explanation == "Reports" and revisions[2].refs == ("late", "b")
    assert [s.state for s in revisions[3].contributors] == ["Withdrawn", "Recovered"]
    assert revisions[-1].detector == "handbook"


def test_cross_problem_infrastructure_batches_and_independent_incidents() -> None:
    a = replace(
        detect(reference())[0], scope="infrastructure", detector="pending", key="pending-C"
    )
    b = replace(a, problem="A", key="latency-A", detector="latency")
    stream = [
        a,
        b,
        replace(b, state="Withdrawn", version=2, available=980),
        replace(a, state="Recovered", version=2, available=980),
        replace(a, key="pending-new", available=990),
        replace(a, state="Withdrawn", version=3, available=1000),
    ]
    first, closed, new, late = group(stream)
    assert len(first.contributors) == 2 and first.state == "Confirmed"
    assert first.key == closed.key == late.key and new.key != closed.key
    assert closed.state == "Recovered" and late.state == "Withdrawn"
    assert group(list(reversed(stream))) == [first, closed, new, late]


def test_late_first_reading_can_join_but_cannot_open_an_investigation() -> None:
    a = detect(reference())[0]
    b = replace(a, key="complaints", detector="complaints", state="Recovering", available=980)
    assert not group([b])
    closed = replace(a, state="Recovered", version=2, available=980)
    done = replace(b, state="Recovered", version=2, available=1100)
    first, waiting, complete = group([a, closed, b, done])
    assert first.key == waiting.key == complete.key == a.key
    assert waiting.state == "Recovering" and waiting.detector == "complaints"
    assert waiting.contributors == (closed, b)
    assert complete.state == "Recovered"
