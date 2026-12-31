"""Run in the disposable Compose project as doctor_app only."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID, uuid4

from isolation import restrict, verify
from pytest import raises as rejects
from sqlalchemy import func, select, text
from storage.access import Conflict, Denied, Missing, Projects, Scope
from storage.bootstrap import CASE, LOCAL, OP, REVISION
from storage.codec import Draft, Input, SchemaCheck, Status
from storage.database import Database, StorageFailure
from storage.history import Analyses, Result, Run, Runs
from storage.repositories import Cases, Specifications
from storage.schema import runs, specs, users
from storage.services import HistoryUnconfirmed, Storage


async def projects(database, actor, user):
    async with database.transaction() as db:
        admin = Projects(db, actor)
        other = await admin.create("other", "Second")
        role = await admin.add_role(
            "reader", "Reader", {"project.read", "results.read"}
        )
        await admin.assign(LOCAL, user, role)
        await admin.assign(other, user, UUID(int=11))
        assert len(await Projects(db, user).visible()) == 2
        with rejects(Denied):
            await Projects(db, user).create("denied", "No")
        with rejects(Denied):
            await admin.add_role("unsafe", "Unsafe", {"users.manage"})
        with rejects(Missing):
            await Cases(db, Scope(actor, other)).load(REVISION)
        with rejects(Denied):
            await Cases(db, Scope(user, LOCAL)).guard("case.write")
        await Cases(db, Scope(user, other)).guard("case.write")
        await admin.replace_permissions(role, {"case.write", "project.read"})
        await Cases(db, Scope(user, LOCAL)).guard("case.write")
        with rejects(Denied):
            await admin.replace_permissions(UUID(int=10), set())
        await admin.change(other, archived=True)
        with rejects(Denied):
            await Cases(db, Scope(actor, other)).guard("case.write")
        await admin.change(other, archived=False)
        await admin.assign(other, user, None)
        with rejects(Denied):
            await Cases(db, Scope(user, other)).guard("project.read")
    return other


async def integrity(database):
    for sql in (
        "DELETE FROM role_permissions WHERE scope='system'",
        "UPDATE test_cases SET id=id",
        "INSERT INTO projects(id,slug,name) VALUES(gen_random_uuid(),'local','Duplicate')",
        "INSERT INTO runs(id,actor_user_id,revision_id,variant,elapsed_us,verdict) SELECT gen_random_uuid(),actor_user_id,id,'normal',1,'pass' FROM revisions",
        "INSERT INTO runs(id,actor_user_id,revision_id,variant,elapsed_us,verdict,status,error_code) SELECT gen_random_uuid(),actor_user_id,id,'normal',1,'error',200,'timeout' FROM revisions",
        "DELETE FROM revisions",
        "UPDATE audit_logs SET outcome='failure'",
        "DELETE FROM audit_logs",
        "DELETE FROM refresh_tokens",
        "DELETE FROM auth_sessions",
        "SELECT password_hash FROM users",
        "INSERT INTO test_cases VALUES(gen_random_uuid(),now(),gen_random_uuid())",
        "INSERT INTO role_permissions SELECT r.id,p.id,'project' FROM roles r,permissions p WHERE r.code='viewer' AND p.code='users.manage'",
        "INSERT INTO project_members SELECT p.id,u.id,r.id,'project' FROM projects p,users u,roles r WHERE r.code='admin'",
        "UPDATE projects SET slug='changed'",
    ):
        with rejects((StorageFailure,Conflict)):
            async with database.transaction() as db:
                await db.execute(text(sql))


async def exercise(database, scope, other):
    storage = Storage(database, scope)
    async with database.transaction() as db:
        base = await Cases(db, scope).load(REVISION)
    draft = Draft(
        input=Input(),
        checks=[SchemaCheck(kind="schema"), Status(kind="status", equals=200)],
    )
    edits = await asyncio.gather(
        *(storage.save_case(OP, draft, base) for _ in range(2)), return_exceptions=True
    )
    assert sum(isinstance(e, Conflict) for e in edits) == 1, edits
    revision = next(e for e in edits if not isinstance(e, Exception))
    now = datetime.now(UTC)
    checks = [Result(index=i, passed=True, expected=1, actual=1) for i in range(2)]

    def record(**changes):
        values = {
            "id": uuid4(),
            "revision_id": revision.id,
            "created_at": now,
            "status": 200,
            "elapsed_us": 1000,
            "results": checks,
        }
        return Run.model_validate(values | changes)

    a = record()
    b = record(
        results=[
            Result(index=0, passed=False, expected=1, actual=None, reason="missing"),
            Result(index=1, passed=True, expected=1, actual=2),
        ],
        safe_body=None,
        variant="missingField",
    )
    error = record(status=None, error="timeout", results=[])
    old = record(revision_id=REVISION, results=[])
    for run in (a, b, error, old):
        await storage.record(run)
    comparison = await storage.compare(a.id, b.id)
    assert comparison == await storage.compare(a.id, b.id, export=True)
    assert comparison["changedChecks"] == [0] and comparison["changedObservations"] == [
        0,
        1,
    ]
    assert comparison["regression"] and comparison["schemaChanged"]
    assert (
        "safeBody" not in comparison["baseline"]
        and comparison["current"]["safeBody"] is None
    )
    assert (await storage.compare(a.id, error.id))["changedObservations"] == []
    with rejects(Conflict):
        await storage.compare(a.id, old.id)
    with rejects(Missing):
        await Storage(database, Scope(scope.actor, other)).compare(a.id, b.id)

    async def diagnosis():
        async with database.transaction() as db:
            return await Analyses(db, scope).diagnose(b.id)

    assert len(set(await asyncio.gather(diagnosis(), diagnosis()))) == 1

    invalid = record(
        results=[
            checks[0],
            Result(index=1, passed=False, expected=1, actual=1, reason="withheld"),
        ]
    )
    with rejects(HistoryUnconfirmed):
        await storage.record(invalid)
    async with database.transaction() as db:
        assert not await db.scalar(select(runs.c.id).where(runs.c.id == invalid.id))
        repo = Runs(db, scope)
        for _ in range(49):
            await repo.save(uuid4(), revision.id, now, a)
        page, cursor = await repo.page(CASE)
        more, end = await repo.page(CASE, cursor)
        assert (
            len(page) == 50 and len({r.id for r in page + more}) == 53 and end is None
        )
        with rejects(Missing):
            await repo.page(CASE, uuid4())
        assert await Cases(db, scope).latest() == [revision.id]

    raw = b'{"openapi":"3.0.3","info":{"title":"test","version":"1"},"paths":{"/items":{"get":{"responses":{"200":{"description":"ok"}}}}}}'
    spec = await storage.import_spec(raw, "application/json")
    async with database.transaction() as db:
        snapshots = await Specifications(db, scope).load(spec)
    with rejects((StorageFailure,Conflict)):
        async with database.transaction() as db:
            await Specifications(db, scope).save(list(snapshots.values()) * 2)
    async with database.transaction() as db:
        assert await db.scalar(select(func.count()).select_from(specs)) == 2


async def main():
    db = Database()
    try:
        async with db.transaction() as session:
            actor = await session.scalar(
                select(users.c.id).where(users.c.username == "synthetic")
            )
            user = await session.scalar(
                select(users.c.id).where(users.c.username == "member")
            )
            assert actor and user
        await integrity(db)
        other = await projects(db, actor, user)
        await exercise(db, Scope(actor, LOCAL), other)
        print(
            "Storage integration passed: constraints, project isolation, concurrency, history, rollback"
        )
    finally:
        await db.close()


def test_postgres():
    restrict()
    verify()
    asyncio.run(main())
