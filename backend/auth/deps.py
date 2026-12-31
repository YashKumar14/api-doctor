from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from storage.access import Missing, Projects, Scope, allowed, require
from storage.schema import projects

from .security import Principal
from .sessions import Accounts, live


def accounts(request: Request) -> Accounts:
    service: Accounts = request.app.state.accounts
    return service


Service = Annotated[Accounts, Depends(accounts)]


def principal(request: Request, service: Service) -> Principal:
    return service.security.decode(request.headers.get("authorization", ""))


Identity = Annotated[Principal, Depends(principal)]


@dataclass
class Context:
    db: AsyncSession
    principal: Principal
    name: str


async def current(
    service: Service, p: Identity, request: Request
) -> AsyncIterator[Context]:
    async with service.database.transaction() as db:
        if request.url.path.startswith("/api/v1/admin/") and request.method != "GET":
            await db.execute(text("SELECT pg_advisory_xact_lock(37194721)"))
        yield Context(db, p, await live(db, p))


Current = Annotated[Context, Depends(current, scope="function")]


def admin(code: str) -> Callable[[Context], Awaitable[Context]]:
    async def guard(ctx: Current) -> Context:
        await Projects(ctx.db, ctx.principal.user).admin(code)
        return ctx

    return guard


@dataclass
class Workspace:
    db: AsyncSession
    scope: Scope


async def authorize(db: AsyncSession, p: Principal, project: UUID, code: str) -> Scope:
    scope = Scope(p.user, project)
    visible = await db.scalar(
        select(projects.c.id).where(
            projects.c.id == project, allowed(p.user, "project.read")
        )
    )
    if not visible:
        raise Missing
    await require(db, scope, code)
    return scope


def permit(code: str) -> Callable[[UUID, Context], Awaitable[Workspace]]:
    async def guard(project_id: UUID, ctx: Current) -> Workspace:
        return Workspace(
            ctx.db, await authorize(ctx.db, ctx.principal, project_id, code)
        )

    return guard
