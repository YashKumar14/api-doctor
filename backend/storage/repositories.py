"""Repositories use an existing service transaction. No session survives dispatch."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from .access import Conflict, Missing, Scope, event, require
from .codec import Draft, Snapshot
from .schema import cases, operations, revisions, specs

OPS = specs.join(operations)
CASES = OPS.join(cases)
VERSIONS = CASES.join(revisions)


@dataclass(frozen=True)
class Revision:
    id: UUID
    case: UUID
    operation: UUID
    spec: UUID
    number: int
    draft: Draft
    snapshot: Snapshot


@dataclass
class Repository:
    db: AsyncSession
    scope: Scope

    async def guard(self, permission: str) -> None:
        await require(self.db, self.scope, permission)

    async def audit(self, action: str, subject: UUID) -> None:
        await event(self.db, self.scope, action, subject)


class Specifications(Repository):
    async def save(self, items: list[Snapshot]) -> UUID:
        await self.guard("spec.import")
        if not items:
            raise ValueError("Empty specification")
        key = uuid4()
        await self.db.execute(
            insert(specs).values(
                id=key,
                project_id=self.scope.project,
                actor_user_id=self.scope.actor,
                format_version=1,
            )
        )
        await self.db.execute(
            insert(operations),
            [dict(specification_id=key, **item.model_dump()) for item in items],
        )
        await self.audit("spec.import", key)
        return key

    async def load(self, key: UUID) -> dict[UUID, Snapshot]:
        await self.guard("project.read")
        rows = await self.db.execute(
            select(operations)
            .select_from(OPS)
            .where(
                specs.c.id == key,
                specs.c.project_id == self.scope.project,
                specs.c.format_version == 1,
            )
            .order_by(operations.c.path, operations.c.method)
        )
        found = {
            r.id: Snapshot(method=r.method, path=r.path, contract=r.contract)
            for r in rows
        }
        if not found:
            raise Missing
        return found


class Cases(Repository):
    async def save(
        self, operation: UUID, draft: Draft, base: Revision | None = None
    ) -> Revision:
        await self.guard("case.write")
        case = base.case if base else uuid4()
        number = 1
        if base:
            locked = await self.db.scalar(
                select(cases.c.operation_id)
                .select_from(CASES)
                .where(specs.c.project_id == self.scope.project, cases.c.id == case)
                .with_for_update(of=cases)
            )
            if not locked:
                raise Missing
            if locked != operation:
                raise ValueError("Operation changed")
            latest = (
                await self.db.execute(
                    select(revisions.c.id, revisions.c.revision_number)
                    .where(revisions.c.case_id == case)
                    .order_by(revisions.c.revision_number.desc())
                    .limit(1)
                )
            ).one()
            if latest.id != base.id:
                raise Conflict
            number = latest.revision_number + 1
        else:
            if not await self.db.scalar(
                select(operations.c.id)
                .select_from(OPS)
                .where(
                    specs.c.project_id == self.scope.project,
                    operations.c.id == operation,
                )
            ):
                raise Missing
            await self.db.execute(insert(cases).values(id=case, operation_id=operation))
        key = uuid4()
        await self.db.execute(
            insert(revisions).values(
                id=key,
                case_id=case,
                revision_number=number,
                actor_user_id=self.scope.actor,
                input=draft.input.model_dump(exclude_unset=True)
                | {
                    "path": draft.input.path,
                    "headers": draft.input.headers,
                    "query": draft.input.query,
                },
                checks=draft.model_dump()["checks"],
            )
        )
        await self.audit("case.write", key)
        return await self.load(key)

    async def load(self, key: UUID) -> Revision:
        await self.guard("project.read")
        row = (
            await self.db.execute(
                select(
                    revisions,
                    operations.c.method,
                    operations.c.path,
                    operations.c.contract,
                    operations.c.specification_id,
                    cases.c.operation_id,
                )
                .select_from(VERSIONS)
                .where(
                    specs.c.project_id == self.scope.project,
                    revisions.c.id == key,
                    specs.c.format_version == 1,
                )
            )
        ).one_or_none()
        if row is None:
            raise Missing
        return Revision(
            row.id,
            row.case_id,
            row.operation_id,
            row.specification_id,
            row.revision_number,
            Draft(input=row.input, checks=row.checks),
            Snapshot(method=row.method, path=row.path, contract=row.contract),
        )

    async def latest(self, after: UUID | None = None) -> list[UUID]:
        await self.guard("project.read")
        ranked = (
            select(
                revisions.c.id,
                cases.c.id.label("case_key"),
                func.row_number()
                .over(
                    partition_by=cases.c.id, order_by=revisions.c.revision_number.desc()
                )
                .label("pos"),
            )
            .select_from(VERSIONS)
            .where(specs.c.project_id == self.scope.project)
            .subquery()
        )
        stmt = (
            select(ranked.c.id)
            .where(ranked.c.pos == 1)
            .order_by(ranked.c.case_key)
            .limit(50)
        )
        if after:
            stmt = stmt.where(ranked.c.case_key > after)
        return list(await self.db.scalars(stmt))
