import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from auth.security import Fault, Principal, Security, load_key
from pydantic import SecretStr


@pytest.fixture(scope="module")
def security():
    return Security(secrets.token_bytes(32))


def test_access_duration(security):
    user = Principal(uuid4(), uuid4())
    token = security.issue(user, datetime.now(UTC) + timedelta(days=7))
    assert security.decode("Bearer " + token) == user
    claims = jwt.decode(token, security.key, algorithms=["HS256"], audience="local-api")
    assert claims["exp"] - claims["iat"] == security.config.access_seconds == 900
    assert "roles" not in claims and "permissions" not in claims


@pytest.mark.parametrize(
    "change",
    [
        {"exp": 1},
        {"aud": "other"},
        {"iss": "other"},
        {"kind": "refresh"},
        {"sid": "invalid"},
        {"iat": 0},
        {"sub": None},
        {"jti": None},
    ],
)
def test_bad_claims(security, change):
    token = security.issue(Principal(uuid4(), uuid4()), datetime.now(UTC) + timedelta(days=7))
    claims = jwt.decode(token, security.key, algorithms=["HS256"], audience="local-api")
    invalid = jwt.encode(
        claims | change, security.key, algorithm="HS256", headers={"typ": "at+jwt"}
    )
    with pytest.raises(Fault):
        security.decode("Bearer " + invalid)


def test_signature_algorithm_and_type(security):
    token = security.issue(Principal(uuid4(), uuid4()), datetime.now(UTC) + timedelta(days=7))
    claims = jwt.decode(token, security.key, algorithms=["HS256"], audience="local-api")
    for other in (
        jwt.encode(claims, secrets.token_bytes(32), headers={"typ": "at+jwt"}),
        jwt.encode(claims, security.key),
        jwt.encode(
            claims,
            secrets.token_bytes(64),
            algorithm="HS512",
            headers={"typ": "at+jwt"},
        ),
    ):
        with pytest.raises(Fault):
            security.decode("Bearer " + other)


def test_weak_key(monkeypatch):
    monkeypatch.setattr("pathlib.Path.read_bytes", lambda _: bytes(32))
    with pytest.raises(RuntimeError):
        load_key()


def test_password_and_limit():
    sec = Security(secrets.token_bytes(32))
    password = SecretStr(secrets.token_urlsafe(48))
    encoded = asyncio.run(sec.hash(password))
    assert encoded.startswith("$argon2id$")
    assert asyncio.run(sec.matches(encoded, password))
    assert not asyncio.run(sec.matches(None, password))
    for _ in range(6):
        sec.throttle("local")
    with pytest.raises(Fault) as exc:
        sec.throttle("local")
    assert exc.value.status == 429
    for i in range(24):
        sec.throttle(str(i))
    with pytest.raises(Fault):
        sec.throttle("next")


@pytest.mark.parametrize("revoked_at", [2, 3, None])
def test_recheck_session_around_dispatch(monkeypatch, revoked_at):
    from contextlib import asynccontextmanager
    from unittest.mock import AsyncMock, Mock

    from auth import domain
    from auth.security import invalid
    from storage.bootstrap import LOCAL, OP, REVISION

    active = False

    @asynccontextmanager
    async def transaction():
        nonlocal active
        assert not active
        active = True
        try:
            yield Mock()
        finally:
            active = False

    async def dispatch(slot):
        assert not active
        return {"status": None, "error": "timeout", "elapsed_us": 5000000}

    service = Mock()
    service.database.transaction = transaction
    live = AsyncMock(
        side_effect=[invalid() if i == revoked_at else "user" for i in (1, 2, 3)]
    )
    monkeypatch.setattr(domain, "live", live)
    monkeypatch.setattr(domain, "authorize", AsyncMock())
    monkeypatch.setattr(domain, "require", AsyncMock())
    pinned = Mock(id=REVISION, operation=OP)
    pinned.snapshot.method = "GET"
    pinned.snapshot.path = "/items/1"
    monkeypatch.setattr(domain.Cases, "load", AsyncMock(return_value=pinned))
    monkeypatch.setattr(domain.execution, "ready", AsyncMock(return_value=True))
    pool = Mock(dispatch=AsyncMock(side_effect=dispatch))
    monkeypatch.setattr(domain, "pool", pool)
    record = AsyncMock()
    monkeypatch.setattr(domain.Storage, "record", record)
    job = domain.Start(revisionId=REVISION, variant="normal")
    call = domain.execute(LOCAL, Principal(uuid4(), uuid4()), service, job)
    if revoked_at:
        with pytest.raises(Fault) as exc:
            asyncio.run(call)
        assert exc.value.status == 401
    else:
        assert asyncio.run(call)["verdict"] == "error"
    assert pool.dispatch.await_count == record.await_count == int(revoked_at != 2)
    if not revoked_at:
        assert [call.args[2] for call in domain.require.await_args_list] == [
            "results.read", "results.read", "run.execute"
        ]


@pytest.mark.parametrize("value", ["", "-1", "0", "3651", "1.5", " 30", "３０"])
def test_invalid_retention(value):
    from settings import retention_days

    with pytest.raises(ValueError):
        retention_days(value)


def test_retention_is_opt_in():
    from settings import retention_days

    assert retention_days(None) is None
    assert retention_days("1") == 1
    assert retention_days("3650") == 3650


@pytest.mark.parametrize("field", ["iat", "exp"])
def test_access_rejects_fractional_dates(security, field):
    token = security.issue(Principal(uuid4(), uuid4()), datetime.now(UTC) + timedelta(days=7))
    claims = jwt.decode(token, security.key, algorithms=["HS256"], audience="local-api")
    claims[field] = float(claims[field])
    malformed = jwt.encode(claims, security.key, headers={"typ": "at+jwt"})
    with pytest.raises(Fault):
        security.decode("Bearer " + malformed)
