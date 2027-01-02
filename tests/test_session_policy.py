"""Control flow only. Database enforcement is tested in the disposable stack."""

import asyncio
import secrets
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from auth.security import Change, Fault, Login, Principal, digest
from auth.sessions import Accounts, live
from sqlalchemy.ext.asyncio import AsyncSession
from storage.maintenance import cleanup
from storage.schema import audit, sessions, tokens


@pytest.fixture
def db():
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def accounts(db):
    @asynccontextmanager
    async def transaction():
        yield db
        db.committed = True

    db.committed = False
    database = Mock(transaction=transaction)
    security = Mock()
    security.config.access_seconds = 900
    return Accounts(database, security)


def family(db, *, consumed=False, expired=False):
    now = datetime.now(UTC)
    row = SimpleNamespace(
        id=uuid4(), user_id=uuid4(), absolute_expires_at=now + timedelta(hours=1)
    )
    token = SimpleNamespace(
        id=uuid4(),
        consumed_at=now if consumed else None,
        expires_at=now if expired else row.absolute_expires_at,
    )
    parent, child = Mock(), Mock()
    parent.one_or_none.return_value = row
    child.one.return_value = token
    db.scalar.return_value = row.id
    db.execute.side_effect = [parent, child, None, None]
    return row


@pytest.mark.parametrize("consumed,expired", [(True, False), (False, True)])
def test_replay_commits_revocation_before_rejection(db, accounts, consumed, expired):
    row = family(db, consumed=consumed, expired=expired)
    with pytest.raises(Fault) as caught:
        asyncio.run(accounts.rotate(secrets.token_urlsafe(32)))
    assert caught.value.status == 401 and db.committed
    revoke, event = [call.args[0] for call in db.execute.await_args_list[-2:]]
    assert revoke.table is sessions and revoke.is_update
    assert event.table is audit and event.is_insert
    params = event.compile().params
    assert params["action"] == "replay" and params["outcome"] == "denied"
    assert params["actor_user_id"] == row.user_id
    accounts.security.issue.assert_not_called()


def test_rotation_replaces_only_digest_and_preserves_expiry(db, accounts):
    row = family(db)
    old = secrets.token_urlsafe(32)
    pair = asyncio.run(accounts.rotate(old))
    assert db.committed and pair.refresh != old
    accounts.security.issue.assert_called_once_with(
        Principal(row.user_id, row.id), row.absolute_expires_at
    )
    consume, insert = [call.args[0] for call in db.execute.await_args_list[-2:]]
    assert consume.is_update and consume.table is tokens
    assert insert.is_insert and insert.table is tokens
    params = insert.compile().params
    assert params["token_digest"] == digest(pair.refresh)
    assert params["expires_at"] == row.absolute_expires_at
    assert pair.refresh not in params.values() and old not in params.values()


def test_inactive_session_cannot_rotate_or_authorize(db, accounts):
    result = Mock()
    result.one_or_none.return_value = None
    db.execute.return_value = result
    db.scalar.return_value = None
    with pytest.raises(Fault):
        asyncio.run(accounts.rotate(secrets.token_urlsafe(32)))
    with pytest.raises(Fault):
        asyncio.run(live(db, Principal(uuid4(), uuid4())))
    assert not db.committed
    accounts.security.issue.assert_not_called()


@pytest.mark.parametrize("role", ["doctor_app", "doctor_boot"])
def test_maintenance_denied_before_writes(db, role):
    db.scalar.return_value = role
    with pytest.raises(PermissionError):
        asyncio.run(cleanup(db, 7))
    db.execute.assert_not_awaited()
    db.scalars.assert_not_awaited()


def test_cleanup_binds_only_locked_families_and_optional_cutoff(db):
    db.scalar.return_value = "doctor_owner"
    locked = [uuid4()]
    children, parents, events = Mock(), Mock(), Mock()
    children.all.return_value = [uuid4(), uuid4()]
    parents.all.return_value = locked
    events.all.return_value = [uuid4()]
    db.scalars.side_effect = [[], locked, children, parents, events]
    assert asyncio.run(cleanup(db, None)) == (0, 0, 0)
    db.execute.assert_not_awaited()
    assert asyncio.run(cleanup(db, 90)) == (2, 1, 1)
    assert db.execute.await_args.args[1] == {"value": "90"}
    for call in db.scalars.await_args_list[2:4]:
        assert call.args[1] == {"ids": locked}
    assert db.scalars.await_args.args[1] == {"days": 90}


def test_login_denied_if_password_reset_during_verification(db, accounts):
    form = Login(username="Demo", password=secrets.token_urlsafe(24))
    db.scalar.side_effect = ["previous", uuid4(), "replacement"]
    accounts.security.matches = AsyncMock(return_value=True)
    with pytest.raises(Fault) as caught:
        asyncio.run(accounts.login(form))
    assert caught.value.status == 401
    accounts.security.throttle.assert_called_once_with("demo")
    accounts.security.issue.assert_not_called()
    db.execute.assert_awaited_once()
    event = db.execute.await_args.args[0]
    assert event.table is audit and event.compile().params["outcome"] == "denied"


def test_concurrent_password_reset_cannot_be_overwritten(db, accounts):
    principal = Principal(uuid4(), uuid4())
    form = Change(current=secrets.token_urlsafe(24), password=secrets.token_urlsafe(24))
    db.scalar.side_effect = ["demo", "previous", principal.user, "demo", "replacement"]
    accounts.security.matches = AsyncMock(return_value=True)
    accounts.security.hash = AsyncMock(return_value="new")
    with pytest.raises(Fault) as caught:
        asyncio.run(accounts.change(principal, form))
    assert caught.value.status == 401
    db.execute.assert_not_awaited()


def test_login_uses_configured_absolute_session_lifetime(db, accounts):
    accounts.security.config.session_seconds = 3600
    accounts.security.matches = AsyncMock(return_value=True)
    db.scalar.side_effect = ["synthetic", uuid4(), "synthetic"]
    form = Login(username="Demo", password=secrets.token_urlsafe(24))
    before = datetime.now(UTC)
    pair = asyncio.run(accounts.login(form))
    after = datetime.now(UTC)
    create, _, token = [call.args[0] for call in db.execute.await_args_list]
    expiry = create.compile().params["absolute_expires_at"]
    assert before + timedelta(hours=1) <= expiry <= after + timedelta(hours=1)
    assert token.compile().params["expires_at"] == expiry
    assert 0 < pair.seconds <= 3600
    assert pair.access_seconds == 900
