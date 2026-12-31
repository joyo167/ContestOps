import pytest

from apps.api.repository import Repository
from database.importer import ingest
from database.seeds.demo import regional
from packages.domain.models import ValidationError


def test_late_import_does_not_change_pinned_counts(repo: Repository) -> None:

    data = regional()
    old = repo.contest("regional")
    result = repo.result(old, "correction-1")
    snapshot = data["snapshot"]
    snapshot["epoch"] = 2
    snapshot["attempts"].append(["regional", "late", "Team-001", "C", 230, "min"])
    snapshot["revisions"].append(["regional", "late", 1, "late-event", "AC"])
    snapshot["revisions"].append(["regional", "r0047", 3, "new-revision", "WA"])
    with repo.pool.connection() as db:
        ingest(db, data)
    current = repo.contest("regional")
    assert repo.incidents(old)[0].affected + 1 == repo.incidents(current)[0].affected
    assert repo.freeze(old).selected["r0047"].ref.revision == 2
    assert repo.freeze(current).selected["r0047"].ref.revision == 3
    with pytest.raises(ValidationError, match="stale_snapshot"):
        repo.save("regional", result)
    with pytest.raises(ValidationError, match="stale_snapshot"):
        repo.result(current, result.proposal)
