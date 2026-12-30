"""One-time local command. No password arguments, environment values or seed accounts."""

import asyncio
import re
import sys
import warnings
from getpass import GetPassWarning, getpass
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .access import Scope, event
from .codec import Snapshot
from .database import Database, StorageFailure
from .schema import cases, operations, projects, revisions, specs, user_roles, users

REVISION, LOCAL, SPEC, OP, CASE = (
    UUID(f"00000000-0000-4000-8000-{n:012}") for n in range(1, 6)
)
EMPTY: dict[str, object] = {"path": {}, "query": {}, "headers": {}}
INTEGER: dict[str, object] = {
    "type": "integer",
    "properties": {},
    "required": [],
    "items": None,
    "enum": [],
    "minimum": None,
    "maximum": None,
}
SEED = {
    "nodes": [
        INTEGER,
        {
            **INTEGER,
            "type": "object",
            "properties": {"id": 0, "quantity": 0},
            "required": ["id", "quantity"],
        },
    ],
    "request": None,
    "body_required": False,
    "responses": [{"status": 200, "schema_id": 1}],
}


async def seeded(db: AsyncSession) -> bool:
    stmt = (
        select(revisions.c.id)
        .select_from(projects.join(specs).join(operations).join(cases).join(revisions))
        .where(
            projects.c.id == LOCAL,
            projects.c.slug == "local",
            specs.c.id == SPEC,
            specs.c.format_version == 1,
            operations.c.id == OP,
            operations.c.method == "GET",
            operations.c.path == "/items/1",
            operations.c.contract == SEED,
            cases.c.id == CASE,
            revisions.c.id == REVISION,
            revisions.c.revision_number == 1,
            revisions.c.input == EMPTY,
            revisions.c.checks == [],
            revisions.c.actor_user_id == specs.c.actor_user_id,
        )
    )
    admin = (
        select(users.c.id)
        .select_from(users.join(user_roles))
        .where(users.c.active, user_roles.c.role_id == UUID(int=10))
        .exists()
    )
    return bool(await db.scalar(stmt.where(admin)))


async def provision(database: Database, name: str, password: str) -> bool:
    if (
        not re.fullmatch("[a-z0-9][a-z0-9_.-]{0,63}", name)
        or not 15 <= len(password) <= 128
        or len(password.encode()) > 512
    ):
        raise ValueError("Invalid username or password length")
    digest = await asyncio.to_thread(PasswordHasher().hash, password)
    async with database.transaction() as db:
        await db.execute(text("SELECT pg_advisory_xact_lock(37194721)"))
        if await db.scalar(select(users.c.id).limit(1)):
            if not await seeded(db):
                raise StorageFailure("Incomplete bootstrap")
            return False
        actor = uuid4()
        await db.execute(
            insert(users).values(id=actor, username=name, password_hash=digest)
        )
        await db.execute(
            insert(user_roles).values(
                user_id=actor, role_id=UUID(int=10), scope="system"
            )
        )
        await db.execute(
            insert(specs).values(
                id=SPEC, project_id=LOCAL, actor_user_id=actor, format_version=1
            )
        )
        Snapshot.model_validate({"method": "GET", "path": "/items/1", "contract": SEED})
        await db.execute(
            insert(operations).values(
                id=OP,
                specification_id=SPEC,
                method="GET",
                path="/items/1",
                contract=SEED,
            )
        )
        await db.execute(insert(cases).values(id=CASE, operation_id=OP))
        await db.execute(
            insert(revisions).values(
                id=REVISION,
                case_id=CASE,
                revision_number=1,
                input=EMPTY,
                checks=[],
                actor_user_id=actor,
            )
        )
        await event(db, Scope(actor, LOCAL), "bootstrap", actor)
        if not await seeded(db):
            raise StorageFailure("Incomplete bootstrap")
        return True


async def main() -> None:
    if not sys.stdin.isatty():
        raise SystemExit("Interactive terminal required")
    warnings.simplefilter("error", GetPassWarning)
    name = input("Admin username: ").strip()
    if not name.isascii():
        raise SystemExit("Username must be ASCII")
    name = name.lower()
    password = getpass("Password (15–128 characters): ")
    if password != getpass("Repeat password: "):
        raise SystemExit("Passwords differ")
    database = Database()
    try:
        created = await provision(database, name, password)
        print("Initialized" if created else "Already initialized")
    finally:
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
