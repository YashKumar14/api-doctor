"""Exercise the real ASGI boundary without a database or network listener."""

import secrets
from http.cookies import SimpleCookie
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from api import create_app
from auth.security import COOKIE, COOKIE_PATH, Principal, invalid
from auth.sessions import Accounts, Pair

ORIGIN = "http://127.0.0.1:8000"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def browser():
    app = create_app()
    service = Mock(spec=Accounts)
    service.security = Mock()
    app.state.accounts = service
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    ) as client:
        yield client, service


def pair():
    return Pair(secrets.token_urlsafe(32), secrets.token_urlsafe(32), 300, 120)


def check_delivery(response, issued):
    assert response.status_code == 200
    assert response.json() == {"accessToken": issued.access, "expiresIn": 120}
    assert response.headers["cache-control"] == "no-store"
    cookie = SimpleCookie(response.headers["set-cookie"])[COOKIE]
    assert cookie.value == issued.refresh
    assert cookie["httponly"] and cookie["samesite"].lower() == "strict"
    assert cookie["path"] == COOKIE_PATH and not cookie["domain"]
    assert int(cookie["max-age"]) == issued.seconds


@pytest.mark.anyio
async def test_login_refresh_logout_cookie_boundary(browser):
    client, service = browser
    original, rotated = pair(), pair()
    service.login.return_value = original
    service.rotate.side_effect = [rotated, None]
    login = await client.post(
        COOKIE_PATH + "/login",
        json={"username": "demo", "password": secrets.token_urlsafe(24)},
    )
    check_delivery(login, original)
    assert "cookie" not in client.build_request("GET", "/api/v1/projects").headers
    check_delivery(await client.post(COOKIE_PATH + "/refresh", json={}), rotated)
    service.rotate.assert_awaited_once_with(original.refresh)
    logout = await client.post(COOKIE_PATH + "/logout", json={})
    assert logout.status_code == 204
    service.rotate.assert_awaited_with(rotated.refresh, logout=True)
    assert COOKIE not in client.cookies


@pytest.mark.anyio
@pytest.mark.parametrize("action", ["login", "refresh", "password", "logout"])
async def test_cross_origin_rejected_before_authentication(browser, action):
    client, service = browser
    response = await client.post(
        COOKIE_PATH + "/" + action,
        json={},
        headers={"Origin": "https://other.invalid"},
    )
    assert response.status_code == 403
    assert not service.mock_calls
    assert "set-cookie" not in response.headers


@pytest.mark.anyio
async def test_failed_refresh_does_not_issue_credentials(browser):
    client, service = browser
    service.rotate.side_effect = invalid()
    response = await client.post(COOKIE_PATH + "/refresh", json={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert "set-cookie" not in response.headers
    assert "accessToken" not in response.json()


@pytest.mark.anyio
async def test_bearer_logout_when_cookie_absent(browser):
    client, service = browser
    principal = Principal(uuid4(), uuid4())
    service.security.decode.return_value = principal
    bearer = "Bearer " + secrets.token_urlsafe(32)
    response = await client.post(
        COOKIE_PATH + "/logout", json={}, headers={"Authorization": bearer}
    )
    assert response.status_code == 204
    service.security.decode.assert_called_once_with(bearer)
    service.logout.assert_awaited_once_with(principal)
    service.rotate.assert_not_awaited()
