"""Admin-only management services. Caller holds the administration lock."""

from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from storage.access import Conflict, Denied, Missing, Projects
from storage.schema import (
    members,
    permissions,
    projects,
    role_permissions,
    roles,
    user_roles,
    users,
)

from .security import Form, Password
from .sessions import log, revoke

BUILT_IN_ROLES = ("admin", "developer", "tester", "viewer")


class NewUser(Password):
    username: str = Field(pattern="^[a-z0-9][a-z0-9_.-]{0,63}$")


class UserEdit(Form):
    active: bool | None = Field(None, strict=True)
    displayName: str | None = Field(None, min_length=1, max_length=100)


class Assignment(Form):
    admin: bool = Field(strict=True)


class Label(Form):
    label: str = Field(min_length=1, max_length=80)


class Role(Label):
    code: str = Field(pattern="^[a-z][a-z0-9_]{0,47}$")
    permissions: set[str] = Field(max_length=32)


class Grants(Form):
    permissions: set[str] = Field(max_length=32)


class Description(Form):
    description: str = Field(min_length=1, max_length=120)


class NewProject(Form):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")


class ProjectEdit(Form):
    name: str | None = Field(None, min_length=1, max_length=100)
    archived: bool | None = Field(None, strict=True)


class Member(Form):
    roleId: UUID


class Management(Projects):
    def __init__(self, db: AsyncSession, actor: UUID):
        super().__init__(db, actor)

    async def create_user(self, name: str, encoded: str) -> UUID:
        await self.admin("users.manage")
        key = uuid4()
        await self.db.execute(
            insert(users).values(id=key, username=name, password_hash=encoded)
        )
        await log(self.db, "users.manage", self.actor, key)
        return key

    async def check_user(self, key: UUID) -> None:
        if not await self.db.scalar(
            select(users.c.id).where(users.c.id == key).with_for_update()
        ):
            raise Missing

    async def retain_admin(self, key: UUID) -> None:
        active = (
            select(users.c.id).join(user_roles).where(users.c.active, users.c.id != key)
        )
        if not await self.db.scalar(active):
            raise Conflict

    async def edit_user(self, key: UUID, form: UserEdit) -> None:
        await self.admin("users.manage")
        await self.check_user(key)
        stmt = update(users).where(users.c.id == key).values(updated_at=func.now())
        if form.active is False:
            await self.retain_admin(key)
            await revoke(self.db, key)
        if form.active is not None:
            stmt = stmt.values(active=form.active)
        if form.displayName is not None:
            stmt = stmt.values(display_name=form.displayName)
        await self.db.execute(stmt)
        await log(self.db, "users.manage", self.actor, key)

    async def reset(self, key: UUID, encoded: str) -> None:
        await self.admin("users.manage")
        await self.check_user(key)
        await self.db.execute(
            update(users)
            .where(users.c.id == key)
            .values(password_hash=encoded, updated_at=func.now())
        )
        await revoke(self.db, key)
        await log(self.db, "users.manage", self.actor, key)

    async def set_admin(self, key: UUID, enabled: bool) -> None:
        await self.admin("users.manage")
        await self.admin("roles.manage")
        await self.check_user(key)
        if enabled:
            role = await self.db.scalar(
                select(roles.c.id).where(roles.c.scope == "system")
            )
            await self.db.execute(
                insert(user_roles).values(user_id=key, role_id=role, scope="system")
            )
        else:
            await self.retain_admin(key)
            await self.db.execute(delete(user_roles).where(user_roles.c.user_id == key))
        await revoke(self.db, key)
        await log(self.db, "roles.manage", self.actor, key)

    async def role_change(self, key: UUID, label: str | None) -> None:
        await self.admin("roles.manage")
        code = await self.db.scalar(
            select(roles.c.code).where(roles.c.id == key, roles.c.scope == "project")
        )
        if not code:
            raise Denied
        if label is None:
            await self.admin("permissions.manage")
            if code in BUILT_IN_ROLES or await self.db.scalar(
                select(members.c.user_id).where(members.c.role_id == key)
            ):
                raise Conflict
            await self.db.execute(
                delete(role_permissions).where(role_permissions.c.role_id == key)
            )
            await self.db.execute(delete(roles).where(roles.c.id == key))
        else:
            await self.db.execute(
                update(roles).where(roles.c.id == key).values(label=label)
            )
        await log(self.db, "roles.manage", self.actor, key)

    async def describe(self, key: UUID, description: str) -> None:
        await self.admin("permissions.manage")
        stmt = (
            update(permissions)
            .where(permissions.c.id == key, permissions.c.scope == "project")
            .values(description=description)
        )
        if not await self.db.scalar(stmt.returning(permissions.c.id)):
            raise Denied
        await log(self.db, "permissions.manage", self.actor, key)

    async def membership(self, project: UUID, user: UUID, role: UUID | None) -> None:
        await self.admin("members.manage")
        await self.check_user(user)
        if not await self.db.scalar(
            select(projects.c.id).where(projects.c.id == project)
        ):
            raise Missing
        if role and not await self.db.scalar(
            select(roles.c.id).where(roles.c.id == role, roles.c.scope == "project")
        ):
            raise Denied
        await self.assign(project, user, role)
