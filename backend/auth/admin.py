from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, func, select
from storage.access import Missing
from storage.schema import (
    audit,
    members,
    permissions,
    projects,
    role_permissions,
    roles,
    user_roles,
    users,
)

from .deps import Context, Service, admin
from .management import (
    BUILT_IN_ROLES,
    Assignment,
    Description,
    Grants,
    Label,
    Management,
    Member,
    NewProject,
    NewUser,
    ProjectEdit,
    Role,
    UserEdit,
)
from .security import Password

router = APIRouter(prefix="/admin")
Users = Annotated[Context, Depends(admin("users.manage"))]
Roles = Annotated[Context, Depends(admin("roles.manage"))]
Permissions = Annotated[Context, Depends(admin("permissions.manage"))]
Projects = Annotated[Context, Depends(admin("projects.manage"))]
Members = Annotated[Context, Depends(admin("members.manage"))]
Offset = Annotated[int, Query(ge=0, le=100000)]
Row = dict[str, Any]


def manage(ctx: Context) -> Management:
    return Management(ctx.db, ctx.principal.user)


async def page(ctx: Context, query: Select[Any], offset: int) -> list[Row]:
    return [
        dict(r)
        for r in (await ctx.db.execute(query.offset(offset).limit(50))).mappings()
    ]


def user_list() -> Select[Any]:
    return (
        select(
            users.c.id,
            users.c.username,
            users.c.display_name.label("displayName"),
            users.c.active,
            user_roles.c.role_id.is_not(None).label("admin"),
        )
        .outerjoin(user_roles)
        .order_by(users.c.username)
    )


@router.get("/users")
async def accounts(ctx: Users, offset: Offset = 0) -> list[Row]:
    return await page(ctx, user_list(), offset)


@router.post("/users", status_code=201)
async def create_account(
    ctx: Users, form: NewUser, service: Service
) -> dict[str, UUID]:
    return {
        "id": await manage(ctx).create_user(
            form.username, await service.security.hash(form.password)
        )
    }


@router.patch("/users/{key}", status_code=204)
async def edit_account(ctx: Users, key: UUID, form: UserEdit) -> None:
    await manage(ctx).edit_user(key, form)


@router.post("/users/{key}/password", status_code=204)
async def reset(ctx: Users, key: UUID, form: Password, service: Service) -> None:
    await manage(ctx).reset(key, await service.security.hash(form.password))


@router.put("/users/{key}/roles", status_code=204)
async def global_assignment(ctx: Users, key: UUID, form: Assignment) -> None:
    await manage(ctx).set_admin(key, form.admin)


@router.get("/roles")
async def role_list(ctx: Roles, offset: Offset = 0) -> list[Row]:
    codes = (
        select(func.array_agg(permissions.c.code))
        .select_from(role_permissions.join(permissions))
        .where(role_permissions.c.role_id == roles.c.id)
        .scalar_subquery()
    )
    return await page(
        ctx,
        select(
            roles.c.id,
            roles.c.code,
            roles.c.scope,
            roles.c.label,
            codes.label("permissions"),
            roles.c.code.in_(BUILT_IN_ROLES).label("builtIn"),
        ).order_by(roles.c.code),
        offset,
    )


@router.post("/roles", status_code=201)
async def create_role(ctx: Roles, form: Role) -> dict[str, UUID]:
    return {"id": await manage(ctx).add_role(form.code, form.label, form.permissions)}


@router.patch("/roles/{key}", status_code=204)
async def edit_role(ctx: Roles, key: UUID, form: Label) -> None:
    await manage(ctx).role_change(key, form.label)


@router.delete("/roles/{key}", status_code=204)
async def delete_role(ctx: Roles, key: UUID) -> None:
    await manage(ctx).role_change(key, None)


@router.get("/permissions")
async def permission_list(ctx: Permissions, offset: Offset = 0) -> list[Row]:
    return await page(
        ctx,
        select(
            permissions.c.id,
            permissions.c.code,
            permissions.c.scope,
            permissions.c.description,
        ).order_by(permissions.c.code),
        offset,
    )


@router.patch("/permissions/{key}", status_code=204)
async def describe(ctx: Permissions, key: UUID, form: Description) -> None:
    await manage(ctx).describe(key, form.description)


@router.put("/roles/{key}/permissions", status_code=204)
async def replace(ctx: Permissions, key: UUID, form: Grants) -> None:
    await manage(ctx).replace_permissions(key, form.permissions)


def project_query() -> Select[Any]:
    return select(
        projects.c.id,
        projects.c.slug,
        projects.c.name,
        projects.c.archived_at.is_not(None).label("archived"),
    ).order_by(projects.c.slug)


@router.get("/projects")
async def project_list(ctx: Projects, offset: Offset = 0) -> list[Row]:
    return await page(ctx, project_query(), offset)


@router.get("/projects/{key}")
async def project(ctx: Projects, key: UUID) -> Row:
    rows = await page(ctx, project_query().where(projects.c.id == key), 0)
    if not rows:
        raise Missing
    return rows[0]


@router.post("/projects", status_code=201)
async def create_project(ctx: Projects, form: NewProject) -> dict[str, UUID]:
    return {"id": await manage(ctx).create(form.slug, form.name)}


@router.patch("/projects/{key}", status_code=204)
async def edit_project(ctx: Projects, key: UUID, form: ProjectEdit) -> None:
    await manage(ctx).change(key, name=form.name, archived=form.archived)


@router.get("/projects/{key}/members")
async def membership_list(ctx: Members, key: UUID, offset: Offset = 0) -> list[Row]:
    query = (
        select(
            members.c.user_id.label("userId"),
            members.c.role_id.label("roleId"),
            users.c.username,
            roles.c.label,
        )
        .select_from(members.join(users).join(roles))
        .where(members.c.project_id == key)
        .order_by(users.c.username)
    )
    return await page(ctx, query, offset)


@router.put("/projects/{key}/members/{user}", status_code=204)
async def assign(ctx: Members, key: UUID, user: UUID, form: Member) -> None:
    await manage(ctx).membership(key, user, form.roleId)


@router.delete("/projects/{key}/members/{user}", status_code=204)
async def remove(ctx: Members, key: UUID, user: UUID) -> None:
    await manage(ctx).membership(key, user, None)


@router.get("/audit")
async def events(
    ctx: Annotated[Context, Depends(admin("audit.read"))], offset: Offset = 0
) -> list[Row]:
    return await page(
        ctx,
        select(audit).order_by(audit.c.created_at.desc(), audit.c.id.desc()),
        offset,
    )
