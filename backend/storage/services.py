"""Short service transactions. Dispatch remains in B1 until authenticated cutover."""

from dataclasses import dataclass
from uuid import UUID

from .access import Scope
from .bootstrap import seeded
from .codec import Draft, project
from .database import Database, StorageFailure
from .history import Run, Runs
from .repositories import Cases, Revision, Specifications


class HistoryUnconfirmed(StorageFailure):
    def __init__(self, run_id: UUID):
        super().__init__(
            "Execution occurred. Reconcile by run ID before any further action."
        )
        self.run_id = run_id


@dataclass(frozen=True)
class Storage:
    database: Database
    scope: Scope

    async def import_spec(self, raw: bytes, media_type: str) -> UUID:
        snapshots = project(raw, media_type)
        async with self.database.transaction() as db:
            if not await seeded(db):
                raise StorageFailure("Bootstrap required")
            return await Specifications(db, self.scope).save(snapshots)

    async def save_case(
        self, operation: UUID, draft: Draft, base: Revision | None = None
    ) -> Revision:
        async with self.database.transaction() as db:
            return await Cases(db, self.scope).save(operation, draft, base)

    async def record(self, run: Run) -> None:
        try:
            async with self.database.transaction() as db:
                await Runs(db, self.scope).save(
                    run.id, run.revision_id, run.created_at, run
                )
        except StorageFailure as exc:
            raise HistoryUnconfirmed(run.id) from exc

    async def compare(
        self, baseline: UUID, current: UUID, *, export: bool = False
    ) -> dict[str, object]:
        async with self.database.transaction() as db:
            return await Runs(db, self.scope).compare(baseline, current, export=export)
