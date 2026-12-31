"""Internal service boundary. Actor IDs must come from verified sessions at cutover."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from correlation import request_id
from sqlalchemy import ColumnElement, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .schema import (
    PROJECT,
    READ,
    SYSTEM,
    audit,
    members,
    permissions,
    projects,
    role_permissions,
    roles,
    user_roles,
    users,
)


class Denied(Exception):
    pass


class Missing(Exception):
    pass


class Conflict(Exception):
    pass


@dataclass(frozen=True)
class Scope:
    actor: UUID
    project: UUID


async def event(db: AsyncSession, scope: Scope, action: str, subject: UUID) -> None:
    await db.execute(
        insert(audit).values(
            actor_user_id=scope.actor,
            project_id=scope.project,
            action=action,
            subject_id=subject,
            outcome="success",
            request_id=request_id(),
        )
    )


def grants(actor: UUID, code: str) -> ColumnElement[bool]:
    links = user_roles if code in SYSTEM else members
    stmt = (
        select(links.c.user_id)
        .join(role_permissions, links.c.role_id == role_permissions.c.role_id)
        .join(permissions, permissions.c.id == role_permissions.c.permission_id)
        .where(links.c.user_id == actor, permissions.c.code == code)
    )
    if links is members:
        stmt = stmt.where(members.c.project_id == projects.c.id)
    return stmt.exists()


def allowed(actor: UUID, code: str) -> ColumnElement[bool]:
    active = select(users.c.id).where(users.c.id == actor, users.c.active).exists()
    if code in SYSTEM:
        return active & grants(actor, code)
    if code not in PROJECT:
        raise Denied
    admin = select(user_roles.c.user_id).where(user_roles.c.user_id == actor).exists()
    return active & (admin | grants(actor, code))


async def require(db: AsyncSession, scope: Scope, code: str) -> None:
    stmt = select(projects.c.id).where(
        projects.c.id == scope.project, allowed(scope.actor, code)
    )
    if code not in READ and code not in SYSTEM:
        stmt = stmt.where(projects.c.archived_at.is_(None)).with_for_update(
            read=True, of=projects
        )
    if not await db.scalar(stmt):
        raise Denied


class Projects:
    def __init__(self, db: AsyncSession, actor: UUID):
        self.db = db
        self.actor = actor

    async def visible(self, after: str = "") -> list[tuple[UUID, str]]:
        query = (
            select(projects.c.id, projects.c.slug)
            .where(allowed(self.actor, "project.read"), projects.c.slug > after)
            .order_by(projects.c.slug)
            .limit(50)
        )
        return [(r.id, r.slug) for r in await self.db.execute(query)]

    async def admin(self, code: str) -> None:
        if code not in SYSTEM or not await self.db.scalar(
            select(allowed(self.actor, code))
        ):
            raise Denied

    async def create(self, slug: str, name: str) -> UUID:
        await self.admin("projects.manage")
        key = uuid4()
        await self.db.execute(insert(projects).values(id=key, slug=slug, name=name))
        await event(self.db, Scope(self.actor, key), "projects.manage", key)
        return key

    async def change(
        self, key: UUID, *, name: str | None = None, archived: bool | None = None
    ) -> None:
        await self.admin("projects.manage")
        stmt = (
            update(projects).where(projects.c.id == key).values(updated_at=func.now())
        )
        if name is not None:
            stmt = stmt.values(name=name)
        if archived is not None:
            stmt = stmt.values(archived_at=func.now() if archived else None)
        if not await self.db.scalar(stmt.returning(projects.c.id)):
            raise Missing
        await event(self.db, Scope(self.actor, key), "projects.manage", key)

    async def add_role(self, code: str, label: str, codes: set[str]) -> UUID:
        await self.admin("roles.manage")
        await self.admin("permissions.manage")
        if not codes.issubset(PROJECT):
            raise Denied
        key = uuid4()
        await self.db.execute(
            insert(roles).values(id=key, code=code, label=label, scope="project")
        )
        await self._map(key, codes)
        await self.db.execute(
            insert(audit).values(
                actor_user_id=self.actor,
                action="roles.manage",
                outcome="success",
                request_id=request_id(),
                subject_id=key,
            )
        )
        return key

    async def _map(self, role: UUID, codes: set[str]) -> None:
        if not codes.issubset(PROJECT):
            raise Denied
        ids = (
            await self.db.scalars(
                select(permissions.c.id).where(
                    permissions.c.scope == "project", permissions.c.code.in_(codes)
                )
            )
        ).all()
        if len(ids) != len(codes):
            raise Missing
        if ids:
            await self.db.execute(
                insert(role_permissions),
                [
                    {"role_id": role, "permission_id": pid, "scope": "project"}
                    for pid in ids
                ],
            )

    async def replace_permissions(self, role: UUID, codes: set[str]) -> None:
        await self.admin("permissions.manage")
        await self.admin("roles.manage")
        # Serialize replacements without granting UPDATE on role identities.
        await self.db.execute(select(func.pg_advisory_xact_lock(role.int % (2**63))))
        if not await self.db.scalar(
            select(roles.c.id).where(roles.c.id == role, roles.c.scope == "project")
        ):
            raise Denied
        if not codes.issubset(PROJECT):
            raise Denied
        await self.db.execute(
            role_permissions.delete().where(
                role_permissions.c.role_id == role,
                role_permissions.c.scope == "project",
            )
        )
        await self._map(role, codes)
        await self.db.execute(
            insert(audit).values(
                actor_user_id=self.actor,
                action="permissions.manage",
                outcome="success",
                request_id=request_id(),
                subject_id=role,
            )
        )

    async def assign(self, project: UUID, user: UUID, role: UUID | None) -> None:
        from sqlalchemy.dialects.postgresql import insert as upsert

        await self.admin("members.manage")
        if role is None:
            await self.db.execute(
                members.delete().where(
                    members.c.project_id == project, members.c.user_id == user
                )
            )
        else:
            stmt = upsert(members).values(
                project_id=project, user_id=user, role_id=role, scope="project"
            )
            await self.db.execute(
                stmt.on_conflict_do_update(
                    index_elements=["project_id", "user_id"], set_={"role_id": role}
                )
            )
        await event(self.db, Scope(self.actor, project), "members.manage", user)
