"""Project-scoped controllers. The B1 worker supports only the fixed sample revision."""

import asyncio
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

import execution
from contracts import REGISTRY
from fastapi import APIRouter, Depends, Request, Response
from storage.access import Missing, require
from storage.bootstrap import CASE, LOCAL, OP, REVISION
from storage.codec import Draft, project
from storage.history import Analyses, Run, Runs
from storage.repositories import Cases, Revision, Specifications
from storage.services import Storage

from .deps import Identity, Service, Workspace, authorize, permit
from .security import Fault, Form
from .sessions import live

router = APIRouter(prefix="/projects/{project_id}")
Read = Annotated[Workspace, Depends(permit("project.read"))]
Write = Annotated[Workspace, Depends(permit("case.write"))]
History = Annotated[Workspace, Depends(permit("results.read"))]
pool = execution.Pool()


class Start(Form):
    revisionId: UUID
    variant: Literal["normal"]


class Save(Form):
    operationId: UUID
    draft: Draft
    baseRevisionId: UUID | None = None


def revision(row: Revision) -> dict[str, Any]:
    return {
        "caseId": row.case,
        "revisionId": row.id,
        "operationId": row.operation,
        "revisionNumber": row.number,
        **row.draft.model_dump(exclude_unset=True),
    }


@router.get("/seed")
async def seed(w: Read) -> dict[str, object]:
    if w.scope.project != LOCAL:
        raise Missing
    await Cases(w.db, w.scope).load(REVISION)
    return {"revisionId": REVISION, "caseId": CASE, "method": "GET", "path": "/items/1"}


@router.get("/ready")
async def readiness(project_id: UUID, p: Identity, service: Service) -> dict[str, bool]:
    async with service.database.transaction() as db:
        await live(db, p)
        await authorize(db, p, project_id, "run.execute")
        if project_id != LOCAL:
            raise Missing
    return {"enabled": await execution.ready()}


@router.post("/runs", status_code=201)
async def execute(
    project_id: UUID, p: Identity, service: Service, job: Start
) -> dict[str, object]:
    async with service.database.transaction() as db:
        await live(db, p)
        scope = await authorize(db, p, project_id, "run.execute")
        await require(db, scope, "results.read")
        pinned = await Cases(db, scope).load(job.revisionId)
        route = (pinned.snapshot.method, pinned.snapshot.path)
        if (
            pinned.id != REVISION
            or pinned.operation != OP
            or REGISTRY.get(route) != "item1"
        ):
            raise Fault(422, "unsupported_fixture")
    if not await execution.ready():
        raise Fault(503, "isolation_unverified")
    # Revalidate admission after probing. Never hold a session through IPC.
    async with service.database.transaction() as db:
        await live(db, p)
        await authorize(db, p, project_id, "run.execute")
        await require(db, scope, "results.read")
    slot = pool.reserve()
    if slot is None:
        raise Fault(429, "capacity_exceeded")
    key = uuid4()
    started = datetime.now(UTC)
    reply = await pool.dispatch(slot)
    body = {"safe_body": reply["safeBody"].model_dump()} if "safeBody" in reply else {}
    run = Run(
        id=key,
        revision_id=job.revisionId,
        created_at=started,
        elapsed_us=reply["elapsed_us"],
        status=reply["status"],
        error=reply.get("error"),
        results=[],
        **body,
    )
    await Storage(service.database, scope).record(run)
    async with service.database.transaction() as db:
        await live(db, p)
        await authorize(db, p, project_id, "results.read")
        await require(db, scope, "run.execute")
    return run.wire()


@router.get("/runs/{key}")
async def get_run(w: History, key: UUID) -> dict[str, object]:
    return (await Runs(w.db, w.scope).load([key]))[key].wire()


@router.get("/runs")
async def history(
    w: History, caseId: UUID, cursor: UUID | None = None
) -> dict[str, object]:
    page, next_key = await Runs(w.db, w.scope).page(caseId, cursor)
    return {"items": [r.wire() for r in page], "next": next_key}


@router.get("/comparison")
async def compare(
    w: Annotated[Workspace, Depends(permit("comparison.read"))],
    baselineId: UUID,
    currentId: UUID,
    response: Response,
    download: bool = False,
) -> dict[str, object]:
    if download:
        response.headers["Content-Disposition"] = (
            'attachment; filename="comparison.json"'
        )
    return await Runs(w.db, w.scope).compare(baselineId, currentId, export=download)


@router.post("/runs/{key}/diagnosis")
async def diagnose(
    w: Annotated[Workspace, Depends(permit("diagnosis.create"))], key: UUID
) -> dict[str, UUID]:
    return {"analysisId": await Analyses(w.db, w.scope).diagnose(key)}


@router.post("/specs", status_code=201)
async def import_spec(
    project_id: UUID, p: Identity, service: Service, request: Request
) -> dict[str, UUID]:
    async with service.database.transaction() as db:
        await live(db, p)
        await authorize(db, p, project_id, "spec.import")
    raw = await request.body()
    items = await asyncio.to_thread(
        project, raw, request.headers["content-type"].split(";")[0]
    )
    async with service.database.transaction() as db:
        await live(db, p)
        scope = await authorize(db, p, project_id, "spec.import")
        return {"specId": await Specifications(db, scope).save(items)}


@router.get("/specs/{key}")
async def spec(w: Read, key: UUID) -> dict[str, object]:
    items = await Specifications(w.db, w.scope).load(key)
    return {
        "specId": key,
        "operations": [{"id": k, **v.model_dump()} for k, v in items.items()],
    }


@router.get("/cases")
async def cases(w: Read, after: UUID | None = None) -> list[UUID]:
    return await Cases(w.db, w.scope).latest(after)


@router.post("/cases", status_code=201)
async def save(w: Write, form: Save) -> dict[str, Any]:
    repo = Cases(w.db, w.scope)
    base = await repo.load(form.baseRevisionId) if form.baseRevisionId else None
    return revision(await repo.save(form.operationId, form.draft, base))


@router.get("/revisions/{key}")
async def get_revision(w: Read, key: UUID) -> dict[str, Any]:
    return revision(await Cases(w.db, w.scope).load(key))
