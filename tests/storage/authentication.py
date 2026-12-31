"""Disposable synthetic principals only. Run inside the isolated test service."""

import asyncio
import secrets
from uuid import UUID, uuid4

import httpx
from api import create_app
from auth.security import COOKIE, Security
from auth.sessions import Accounts
from isolation import restrict, verify
from pydantic import SecretStr
from sqlalchemy import select, update
from storage.database import Database
from storage.schema import users

BASE = "http://127.0.0.1:8000"
ROOT = "/api/v1"
PASSWORD = secrets.token_urlsafe(24)


class Browser:
    def __init__(self, app):
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url=BASE,
            headers={"origin": BASE, "content-type": "application/json"},
        )
        self.access = ""

    async def call(self, method, path, status=200, body=None):
        response = await self.client.request(method, ROOT + path, json=body)
        assert response.status_code == status, (
            method,
            path,
            response.status_code,
            status,
        )
        if status >= 400:
            assert PASSWORD not in response.text
        if status != 204:
            return response.json()

    async def login(self, name, password=PASSWORD, status=200):
        response = await self.call(
            "POST", "/auth/login", status, {"username": name, "password": password}
        )
        if status == 200:
            self.access = response["accessToken"]
            self.client.headers["Authorization"] = "Bearer " + self.access


async def denied(browser, status, key):
    for method, path in [
        ("GET", "users"),
        ("POST", "users"),
        ("PATCH", f"users/{key}"),
        ("POST", f"users/{key}/password"),
        ("PUT", f"users/{key}/roles"),
        ("GET", "roles"),
        ("POST", "roles"),
        ("PATCH", f"roles/{key}"),
        ("DELETE", f"roles/{key}"),
        ("GET", "permissions"),
        ("PATCH", f"permissions/{key}"),
        ("PUT", f"roles/{key}/permissions"),
        ("GET", "projects"),
        ("POST", "projects"),
        ("PATCH", f"projects/{key}"),
        ("GET", f"projects/{key}"),
        ("GET", f"projects/{key}/members"),
        ("PUT", f"projects/{key}/members/{key}"),
        ("DELETE", f"projects/{key}/members/{key}"),
        ("GET", "audit"),
    ]:
        await browser.call(
            method, "/admin/" + path, status, {} if method != "GET" else None
        )


async def check_reset(db, admin, member, account_id):
    path = f"/admin/users/{account_id}/password"
    async with db.transaction() as session:
        await session.execute(
            select(users.c.id).where(users.c.id == UUID(account_id)).with_for_update()
        )
        error = await admin.call("POST", path, 503, {"password": PASSWORD})
        assert error["code"] == "storage_unavailable"
    await member.call("GET", "/auth/me")
    response = await admin.client.post(ROOT + path, json={"password": PASSWORD})
    assert response.status_code == 204
    events = await admin.call("GET", "/admin/audit")
    assert events[0]["request_id"] == response.headers["X-Request-ID"]
    assert 2 <= len(events) <= 50
    shifted = await admin.call("GET", "/admin/audit?offset=1")
    assert shifted[: len(events) - 1] == events[1:]
    await admin.call("GET", "/admin/audit?offset=100001", 422)


async def exercise(app, db):
    admin = Browser(app)
    await denied(admin, 401, uuid4())
    await admin.login("synthetic", "incorrect", 401)
    await admin.login("synthetic")
    me = await admin.call("GET", "/auth/me")
    key = me["id"]
    await admin.call("PATCH", f"/admin/users/{key}", 409, {"active": False})
    await admin.call("PUT", f"/admin/users/{key}/roles", 409, {"admin": False})
    local = (await admin.call("GET", "/projects"))[0]["id"]
    seed = await admin.call("GET", f"/projects/{local}/seed")
    job = {"revisionId": seed["revisionId"], "variant": "normal"}
    await admin.call("POST", f"/projects/{local}/runs", 503, job)
    await admin.call("POST", f"/projects/{local}/runs", 422, {**job, "url": "marker"})
    await admin.call(
        "POST", f"/projects/{local}/runs", 404, {**job, "revisionId": str(uuid4())}
    )
    tag = secrets.token_hex(4)
    project = (
        await admin.call(
            "POST", "/admin/projects", 201, {"slug": "second-" + tag, "name": "Second"}
        )
    )["id"]
    roles = await admin.call("GET", "/admin/roles")
    for builtin in roles:
        if builtin["code"] in {"developer", "tester", "viewer"}:
            assert builtin["builtIn"] is True
            await admin.call("DELETE", f"/admin/roles/{builtin['id']}", 409)
    custom = await admin.call(
        "POST",
        "/admin/roles",
        201,
        {"code": "custom_" + tag, "label": "Custom", "permissions": ["project.read"]},
    )
    await admin.call(
        "PUT",
        f"/admin/roles/{custom['id']}/permissions",
        403,
        {"permissions": ["users.manage"]},
    )
    await admin.call("PATCH", f"/admin/roles/{custom['id']}", 204, {"label": "Reader"})
    await admin.call(
        "PUT",
        f"/admin/roles/{custom['id']}/permissions",
        204,
        {"permissions": ["project.read"]},
    )
    for permission in await admin.call("GET", "/admin/permissions"):
        expected = 204 if permission["scope"] == "project" else 403
        await admin.call(
            "PATCH",
            f"/admin/permissions/{permission['id']}",
            expected,
            {"description": "Synthetic"},
        )
    await admin.call("GET", f"/admin/projects/{project}")
    await admin.call("GET", f"/admin/projects/{project}/members")
    await admin.call("GET", "/admin/projects")
    await admin.call("GET", "/admin/users")
    assert not (await admin.call("GET", f"/projects/{local}/ready"))["enabled"]
    rev = await admin.call("GET", f"/projects/{local}/revisions/{seed['revisionId']}")
    await admin.call("GET", f"/projects/{local}/cases")
    await admin.call("GET", f"/projects/{local}/runs?caseId={seed['caseId']}")
    await admin.call("GET", f"/projects/{project}/revisions/{seed['revisionId']}", 404)
    await admin.call(
        "POST",
        f"/projects/{project}/cases",
        404,
        {"operationId": rev["operationId"], "draft": {"input": {}, "checks": []}},
    )
    name = "tester" + tag
    account = await admin.call(
        "POST", "/admin/users", 201, {"username": name, "password": PASSWORD}
    )
    member = Browser(app)
    await member.login(name)
    assert not await member.call("GET", "/projects")
    assignment = f"/admin/projects/{project}/members/{account['id']}"
    for role in [*roles, custom]:
        reserved = role.get("scope") == "system"
        await admin.call(
            "PUT", assignment, 403 if reserved else 204, {"roleId": role["id"]}
        )
        if reserved:
            continue
        await denied(member, 403, key)
        await member.call("GET", f"/projects/{local}/seed", 404)
        await member.call("GET", f"/projects/{local}/runs?caseId={seed['caseId']}", 404)
        await member.call("GET", f"/projects/{local}/revisions/{seed['revisionId']}", 404)
        await member.call("POST", f"/projects/{local}/runs", 404, job)
        expected = 404 if "run.execute" in (role.get("permissions") or []) else 403
        await member.call("POST", f"/projects/{project}/runs", expected, job)
        visible = await member.call("GET", "/projects")
        assert [x["id"] for x in visible] == [project]
    raw = {
        "openapi": "3.0.3",
        "info": {"title": "demo", "version": "1"},
        "paths": {"/items": {"get": {"responses": {"200": {"description": "ok"}}}}},
    }
    spec = await admin.call("POST", f"/projects/{project}/specs", 201, raw)
    await member.call("GET", f"/projects/{project}/specs/{spec['specId']}")
    await admin.call("GET", f"/projects/{local}/specs/{spec['specId']}", 404)
    await admin.call("PATCH", f"/admin/projects/{project}", 204, {"archived": True})
    await admin.call("POST", f"/projects/{project}/specs", 403, raw)
    await admin.call("POST", f"/projects/{project}/runs", 403, job)
    await member.call("GET", f"/projects/{project}/specs/{spec['specId']}")
    await admin.call("PATCH", f"/admin/projects/{project}", 204, {"archived": False})
    await admin.call("DELETE", assignment, 204)
    assert not await member.call("GET", "/projects")
    await admin.call("DELETE", f"/admin/roles/{custom['id']}", 204)
    await member.call("GET", f"/projects/{project}/specs/{spec['specId']}", 404)
    await admin.call(
        "POST", "/auth/password", 403, {"current": "wrong", "password": PASSWORD}
    )
    await admin.call("GET", "/auth/me")
    await admin.call("GET", "/admin/audit")
    await member.call(
        "POST", "/auth/password", 204, {"current": PASSWORD, "password": PASSWORD + "a"}
    )
    await member.call("GET", "/auth/me", 401)
    await member.login(name, PASSWORD + "a")
    await check_reset(db, admin, member, account["id"])
    await member.call("GET", "/auth/me", 401)
    await member.login(name)
    await admin.call("PATCH", f"/admin/users/{account['id']}", 204, {"active": False})
    await member.call("GET", "/auth/me", 401)
    await member.login(name, PASSWORD, 401)
    await admin.call("PATCH", f"/admin/users/{account['id']}", 204, {"active": True})
    await member.login(name)
    cookie = member.client.cookies.get(COOKIE)

    async def refresh():
        return await member.client.post(
            ROOT + "/auth/refresh", json={}, headers={"cookie": f"{COOKIE}={cookie}"}
        )

    both = await asyncio.gather(refresh(), refresh())
    assert sorted(r.status_code for r in both) == [200, 401]
    winner = next(r for r in both if r.status_code == 200)
    replayed = await member.client.post(
        ROOT + "/auth/refresh", json={},
        headers={"cookie": f"{COOKIE}={winner.cookies[COOKIE]}"},
    )
    assert replayed.status_code == 401
    await member.call("GET", "/auth/me", 401)
    await admin.call("PUT", f"/admin/users/{account['id']}/roles", 204, {"admin": True})

    async def demote(target):
        return await admin.client.put(
            ROOT + f"/admin/users/{target}/roles", json={"admin": False}
        )

    replies = await asyncio.gather(demote(account["id"]), demote(key))
    assert sum(r.status_code == 204 for r in replies) == 1
    assert all(r.status_code in (204, 401, 409, 403) for r in replies)
    await admin.client.aclose()
    await member.client.aclose()


async def run():
    app = create_app()
    db = Database()
    security = Security(secrets.token_bytes(32))
    app.state.accounts = Accounts(db, security)
    try:
        encoded = await security.hash(SecretStr(PASSWORD))
        async with db.transaction() as session:
            await session.execute(
                update(users)
                .where(users.c.username == "synthetic")
                .values(password_hash=encoded)
            )
        await exercise(app, db)
    finally:
        await db.close()


def test_auth():
    restrict()
    verify()
    asyncio.run(run())
