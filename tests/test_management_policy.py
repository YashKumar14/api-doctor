"""Exercise service authorization without relying on HTTP route guards."""

import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from auth.management import Management, UserEdit
from sqlalchemy.ext.asyncio import AsyncSession
from storage.access import Conflict, Denied
from storage.schema import SYSTEM, audit, sessions, users


@pytest.fixture
def service():
    return Management(AsyncMock(spec=AsyncSession), uuid4())


@pytest.mark.parametrize(
    "method,args,permission",
    [
        ("create_user", ("synthetic", "unused"), "users.manage"),
        ("edit_user", (uuid4(), UserEdit(active=False)), "users.manage"),
        ("reset", (uuid4(), "unused"), "users.manage"),
        ("set_admin", (uuid4(), True), "users.manage"),
        ("role_change", (uuid4(), "label"), "roles.manage"),
        ("describe", (uuid4(), "description"), "permissions.manage"),
        ("membership", (uuid4(), uuid4(), None), "members.manage"),
    ],
)
def test_denied_management_stops_before_target_lookup(service, method, args, permission):
    service.db.scalar.return_value = False
    with pytest.raises(Denied):
        asyncio.run(getattr(service, method)(*args))
    service.db.scalar.assert_awaited_once()
    query = service.db.scalar.await_args.args[0]
    assert permission in query.compile().params.values()
    service.db.execute.assert_not_awaited()


@pytest.mark.parametrize("code", SYSTEM)
def test_reserved_permissions_cannot_be_delegated(service, code):
    service.db.scalar.return_value = True
    with pytest.raises(Denied):
        asyncio.run(service.add_role("custom", "Custom", {"project.read", code}))
    service.db.execute.assert_not_awaited()


@pytest.mark.parametrize("code", ["developer", "tester", "viewer"])
def test_default_roles_are_protected_even_if_unused(service, code):
    service.db.scalar.side_effect = [True, code, True]
    with pytest.raises(Conflict):
        asyncio.run(service.role_change(uuid4(), None))
    service.db.execute.assert_not_awaited()


def test_last_admin_cannot_be_disabled(service):
    service.db.scalar.side_effect = [True, service.actor, None]
    with pytest.raises(Conflict):
        asyncio.run(service.edit_user(service.actor, UserEdit(active=False)))
    service.db.execute.assert_not_awaited()


def test_admin_assignment_also_requires_role_permission(service):
    service.db.scalar.side_effect = [True, False]
    with pytest.raises(Denied):
        asyncio.run(service.set_admin(uuid4(), True))
    service.db.execute.assert_not_awaited()


@pytest.mark.parametrize("operation", ["reset", "disable"])
def test_account_changes_revoke_sessions_and_audit_target(service, operation):
    user = uuid4()
    service.db.scalar.side_effect = [True, user, service.actor]
    if operation == "reset":
        asyncio.run(service.reset(user, "synthetic"))
    else:
        asyncio.run(service.edit_user(user, UserEdit(active=False)))
    statements = [call.args[0] for call in service.db.execute.await_args_list]
    assert {s.table for s in statements} == {users, sessions, audit}
    event = statements[-1].compile().params
    assert event["actor_user_id"] == service.actor
    assert event["subject_id"] == user
    assert "synthetic" not in event.values()
