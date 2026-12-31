from fastapi import APIRouter, Request, Response
from sqlalchemy import select
from storage.access import allowed
from storage.schema import PROJECT, SYSTEM

from .admin import Offset, Row, page, project_query
from .deps import Current, Identity, Service
from .security import COOKIE, COOKIE_PATH, Change, Login, invalid
from .sessions import Pair

router = APIRouter()


def deliver(response: Response, pair: Pair) -> dict[str, str | int]:
    response.set_cookie(
        COOKIE,
        pair.refresh,
        max_age=pair.seconds,
        httponly=True,
        samesite="strict",
        path=COOKIE_PATH,
        secure=False,
    )
    return {"accessToken": pair.access, "expiresIn": pair.access_seconds}


@router.post("/auth/login")
async def login(service: Service, form: Login, response: Response) -> dict[str, str | int]:
    return deliver(response, await service.login(form))


@router.post("/auth/refresh")
async def refresh(
    service: Service, request: Request, response: Response
) -> dict[str, str | int]:
    pair = await service.rotate(request.cookies.get(COOKIE, ""))
    if pair is None:
        raise invalid()
    return deliver(response, pair)


@router.post("/auth/logout", status_code=204)
async def logout(service: Service, request: Request, response: Response) -> None:
    cookie = request.cookies.get(COOKIE)
    if cookie:
        await service.rotate(cookie, logout=True)
    else:
        await service.logout(
            service.security.decode(request.headers.get("authorization", ""))
        )
    response.delete_cookie(COOKIE, path=COOKIE_PATH, httponly=True, samesite="strict")


@router.post("/auth/password", status_code=204)
async def password(
    service: Service, p: Identity, form: Change, response: Response
) -> None:
    await service.change(p, form)
    response.delete_cookie(COOKIE, path=COOKIE_PATH, httponly=True, samesite="strict")


@router.get("/auth/me")
async def me(ctx: Current) -> Row:
    actor = ctx.principal.user
    grants = (
        (await ctx.db.execute(select(*(allowed(actor, c).label(c) for c in SYSTEM))))
        .mappings()
        .one()
    )
    return {
        "id": actor,
        "username": ctx.name,
        "permissions": [code for code in SYSTEM if grants[code]],
    }


@router.get("/projects")
async def visible(ctx: Current, offset: Offset = 0) -> list[Row]:
    actor = ctx.principal.user
    query = (
        project_query()
        .add_columns(*(allowed(actor, c).label(c) for c in PROJECT))
        .where(allowed(actor, "project.read"))
    )
    rows = await page(ctx, query, offset)
    for row in rows:
        row["permissions"] = [code for code in PROJECT if row.pop(code)]
    return rows
