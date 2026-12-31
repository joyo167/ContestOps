from psycopg_pool import ConnectionPool

from apps.api.repository import Repository
from apps.api.schemas import Preview
from apps.api.service import preview
from database.config import dsn


def prepare(repo: Repository) -> None:
    for contest in repo.contests():
        if contest.contest in ("synthetic-1", "regional"):
            result = preview(
                repo,
                contest,
                "inc-001",
                Preview(proposal="correction-1", snapshot=contest.snapshot),
            )
            print(
                contest.title,
                result.impact.changed_ranks,
                "changed ranks",
                len(result.impact.indirect),
                "indirect",
            )


if __name__ == "__main__":
    with ConnectionPool(
        dsn(), min_size=1, max_size=2, open=False, kwargs={"autocommit": True}
    ) as pool:
        prepare(Repository(pool))
