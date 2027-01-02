"""Final run snapshots, disclosure-safe comparison and immutable diagnosis."""

from collections import defaultdict
from datetime import datetime
from typing import Any, Literal, Self
from uuid import UUID, uuid4

from pydantic import Field, model_validator
from sqlalchemy import Select, func, insert, null, select, tuple_
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .access import Conflict, Missing
from .codec import Name, Strict, Value
from .repositories import CASES, VERSIONS, Cases, Repository
from .schema import analyses, cases, results, revisions, runs, specs

HISTORY = VERSIONS.join(runs)
Evidence = Value | dict[Name, Value] | list[Value]


class Result(Strict):
    index: int = Field(ge=0, lt=128)
    passed: bool
    expected: Evidence
    actual: Evidence
    reason: (
        Literal["missing", "withheld", "invalid_json", "mismatch", "missing_schema"]
        | None
    ) = None


class Outcome(Strict):
    status: int | None = Field(ge=100, le=599)
    elapsed_us: int = Field(ge=0)
    variant: Literal["normal", "missingField"] = "normal"
    safe_body: Evidence = None
    error: Literal["timeout", "transport", "response_limit", "encoding"] | None = None
    results: list[Result] = Field(max_length=128)

    @model_validator(mode="after")
    def validate_state(self) -> Self:
        if (self.error is None) == (self.status is None):
            raise ValueError("Inconsistent response")
        if self.error and (self.results or "safe_body" in self.model_fields_set):
            raise ValueError("Partial evidence")
        if [r.index for r in self.results] != list(range(len(self.results))):
            raise ValueError("Incomplete check order")
        return self

    @property
    def verdict(self) -> str:
        if self.error:
            return "error"
        if not self.results:
            return "unchecked"
        return "pass" if all(r.passed for r in self.results) else "fail"


class Run(Outcome):
    id: UUID
    revision_id: UUID
    created_at: datetime

    def wire(self) -> dict[str, object]:
        data: dict[str, object] = {
            "id": str(self.id),
            "revisionId": str(self.revision_id),
            "createdAt": self.created_at.isoformat(),
            "variant": self.variant,
            "status": self.status,
            "elapsedMs": self.elapsed_us / 1000,
            "verdict": self.verdict,
            "results": [r.model_dump(exclude_none=False) for r in self.results],
        }
        if "safe_body" in self.model_fields_set:
            data["safeBody"] = self.safe_body
        if self.error:
            data["error"] = self.error
        return data


def typed_equal(left: object, right: object) -> bool:
    if type(left) is not type(right):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            typed_equal(v, right[k]) for k, v in left.items()
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            typed_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    return left == right


def changed(a: Result, b: Result) -> bool:
    if "withheld" in (a.reason, b.reason):
        return False
    return (a.reason == "missing") != (b.reason == "missing") or not typed_equal(
        a.actual, b.actual
    )


class Runs(Repository):
    async def save(
        self, key: UUID, revision: UUID, started: datetime, outcome: Outcome
    ) -> None:
        await self.guard("run.execute")
        pinned = await Cases(self.db, self.scope).load(revision)
        if not outcome.error and len(pinned.draft.checks) != len(outcome.results):
            raise ValueError("Missing results")
        body = outcome.safe_body if "safe_body" in outcome.model_fields_set else null()
        await self.db.execute(
            insert(runs).values(
                id=key,
                revision_id=revision,
                created_at=started,
                actor_user_id=self.scope.actor,
                variant=outcome.variant,
                elapsed_us=outcome.elapsed_us,
                status=outcome.status,
                safe_body=body,
                verdict=outcome.verdict,
                error_code=outcome.error,
            )
        )
        if outcome.results:
            await self.db.execute(
                insert(results),
                [
                    {
                        "run_id": key,
                        "check_index": r.index,
                        "passed": r.passed,
                        "expected": r.expected,
                        "actual": r.actual,
                        "reason": r.reason,
                    }
                    for r in outcome.results
                ],
            )
        await self.audit("run.execute", key)

    def query(self) -> Select[tuple[Any, ...]]:
        return (
            select(
                runs,
                runs.c.safe_body.is_not(None).label("present"),
                func.jsonb_array_length(revisions.c.checks).label("check_count"),
            )
            .select_from(HISTORY)
            .where(specs.c.project_id == self.scope.project)
        )

    async def load(self, keys: list[UUID]) -> dict[UUID, Run]:
        await self.guard("results.read")
        if len(keys) > 50:
            raise ValueError("Page limit")
        rows = (await self.db.execute(self.query().where(runs.c.id.in_(keys)))).all()
        if len(rows) != len(set(keys)):
            raise Missing
        grouped: dict[UUID, list[Result]] = defaultdict(list)
        stmt = (
            select(results)
            .select_from(HISTORY.join(results))
            .where(specs.c.project_id == self.scope.project, runs.c.id.in_(keys))
            .order_by(results.c.check_index)
        )
        for r in await self.db.execute(stmt):
            grouped[r.run_id].append(
                Result(
                    index=r.check_index,
                    passed=r.passed,
                    expected=r.expected,
                    actual=r.actual,
                    reason=r.reason,
                )
            )
        found = {}
        for row in rows:
            body = {"safe_body": row.safe_body} if row.present else {}
            run = Run(
                id=row.id,
                revision_id=row.revision_id,
                created_at=row.created_at,
                elapsed_us=row.elapsed_us,
                variant=row.variant,
                status=row.status,
                error=row.error_code,
                results=grouped[row.id],
                **body,
            )
            if run.verdict != row.verdict or (
                not run.error and len(run.results) != row.check_count
            ):
                raise Conflict
            found[row.id] = run
        return found

    async def page(
        self, case: UUID, cursor: UUID | None = None
    ) -> tuple[list[Run], UUID | None]:
        await self.guard("results.read")
        if not await self.db.scalar(
            select(cases.c.id)
            .select_from(CASES)
            .where(cases.c.id == case, specs.c.project_id == self.scope.project)
        ):
            raise Missing
        stmt = self.query().where(revisions.c.case_id == case)
        if cursor:
            anchor = (
                await self.db.execute(stmt.where(runs.c.id == cursor))
            ).one_or_none()
            if not anchor:
                raise Missing
            stmt = stmt.where(
                tuple_(runs.c.created_at, runs.c.id) < (anchor.created_at, anchor.id)
            )
        ids = [
            r.id
            for r in await self.db.execute(
                stmt.order_by(runs.c.created_at.desc(), runs.c.id.desc()).limit(51)
            )
        ]
        loaded = await self.load(ids[:50])
        return [loaded[k] for k in ids[:50]], ids[49] if len(ids) > 50 else None

    async def compare(
        self, baseline: UUID, current: UUID, *, export: bool = False
    ) -> dict[str, object]:
        await self.guard("comparison.read")
        if export:
            await self.guard("results.export")
        pair = await self.load([baseline, current])
        a, b = pair[baseline], pair[current]
        if a.revision_id != b.revision_id:
            raise Conflict
        revision = await Cases(self.db, self.scope).load(a.revision_id)
        aligned = list(zip(a.results, b.results, strict=False))
        flips = [x.index for x, y in aligned if x.passed != y.passed]
        schemas = [
            x.index
            for x, _ in aligned
            if revision.draft.checks[x.index].kind == "schema"
        ]
        return {
            "baseline": a.wire(),
            "current": b.wire(),
            "changedChecks": flips,
            "changedObservations": [x.index for x, y in aligned if changed(x, y)],
            "schemaChanged": bool(set(flips) & set(schemas)) if schemas else None,
            "statusChanged": a.status != b.status,
            "regression": a.verdict == "pass" and b.verdict == "fail",
        }


class Analyses(Repository):
    async def diagnose(self, key: UUID) -> UUID:
        await self.guard("diagnosis.create")
        run = (await Runs(self.db, self.scope).load([key]))[key]
        if run.verdict != "fail":
            raise Conflict
        stmt = pg_insert(analyses).values(
            id=uuid4(),
            run_id=key,
            actor_user_id=self.scope.actor,
            source="fallback",
            contract_excerpt={"status": run.status},
            hypotheses=[],
            next_steps=["Inspect the failed checks."],
        )
        await self.db.execute(stmt.on_conflict_do_nothing(index_elements=["run_id"]))
        found = await self.db.scalar(
            select(analyses.c.id)
            .select_from(HISTORY.join(analyses))
            .where(specs.c.project_id == self.scope.project, analyses.c.run_id == key)
        )
        if not isinstance(found, UUID):
            raise Missing
        await self.audit("diagnosis.create", found)
        return found
