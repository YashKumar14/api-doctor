"""Validate the runtime boundary without starting containers or connecting to SQL."""

import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import execution
import jwt
import pytest
import yaml
from auth.security import Fault, Principal, Security
from auth.sessions import Accounts
from pydantic import ValidationError
from settings import Settings
from storage import database

LIMITS = {
    "access_seconds": (60, 900),
    "session_seconds": (3600, 604800),
    "auth_per_account": (1, 6),
    "auth_per_instance": (1, 30),
    "runs_per_minute": (1, 30),
    "execution_seconds": (1, 5),
    "probe_ms": (100, 1000),
    "db_pool_size": (1, 4),
    "db_pool_wait_seconds": (1, 5),
    "db_connect_seconds": (2, 5),
    "db_statement_ms": (1000, 5000),
    "db_lock_ms": (250, 3000),
}


@pytest.mark.parametrize("field", LIMITS)
def test_bounds(field):
    low, high = LIMITS[field]
    env = {"DOCTOR_AUTH_PER_ACCOUNT": "1", "DOCTOR_DB_LOCK_MS": "250"}
    key = "DOCTOR_" + field.upper()
    for value in (low, high):
        assert getattr(Settings.from_env(env | {key: str(value)}), field) == value
    for value in (low - 1, high + 1):
        with pytest.raises(ValueError, match=key):
            Settings.from_env(env | {key: str(value)})


@pytest.mark.parametrize("value", ["", " 5", "05", "-1", "1.0", "５", "nan", "SENSITIVE"])
def test_malformed_settings_do_not_echo_input(value):
    with pytest.raises(ValueError) as caught:
        Settings.from_env({"DOCTOR_EXECUTION_SECONDS": value})
    assert str(caught.value) == "Expected a positive decimal integer for DOCTOR_EXECUTION_SECONDS"


def test_inconsistent_and_immutable():
    with pytest.raises(ValueError, match="Account rate"):
        Settings.from_env({"DOCTOR_AUTH_PER_INSTANCE": "3"})
    with pytest.raises(ValueError, match="lock timeout"):
        Settings.from_env({"DOCTOR_DB_STATEMENT_MS": "3000"})
    with pytest.raises(ValidationError):
        Settings().runs_per_minute = 31
    with pytest.raises(ValidationError):
        Settings.model_validate({"db_pool_size": True})


def test_template_and_compose_match_python_defaults():
    template = dict(
        line.split("=", 1)
        for line in Path(".env.example").read_text().splitlines()
        if line and not line.startswith("#")
    )
    assert template.pop("DOCTOR_KEY_FILE") == "./.secrets/jwt"
    assert set(LIMITS) == set(Settings.model_fields)
    assert template == {
        "DOCTOR_" + k.upper(): str(v) for k, v in Settings().model_dump().items()
    }
    storage = yaml.safe_load(Path("compose.storage.yaml").read_text())
    services = storage["services"]
    api = services["api"]
    assert api["environment"] == {
        k: "${" + k + "-" + v + "}" for k, v in template.items()
    }
    assert api["secrets"] == ["jwt"]
    assert storage["secrets"]["jwt"]["file"] == "${DOCTOR_KEY_FILE:-./.secrets/jwt}"
    for service in ("migrate", "bootstrap", "store"):
        assert services[service]["environment"] == {
            k: v for k, v in api["environment"].items() if k.startswith("DOCTOR_DB_")
        }
    stack = yaml.safe_load(Path("compose.yaml").read_text())["services"]
    for name in ("first", "second"):
        assert stack[name]["environment"] == {
            "DOCTOR_EXECUTION_SECONDS": api["environment"]["DOCTOR_EXECUTION_SECONDS"]
        }
        assert "secrets" not in stack[name]


def test_unrelated_environment_cannot_override_policy():
    values = Settings.from_env({
        "DOCTOR_JWT_SECRET": "SENSITIVE",
        "DOCTOR_ALLOWED_HOST": "other.invalid",
        "DOCTOR_WORKER_URL": "https://other.invalid",
        "DOCTOR_AUDIT_RETENTION_DAYS": "1",
    })
    assert values == Settings()
    assert "SENSITIVE" not in repr(values)


def test_short_access_lifetime_and_limits(monkeypatch):
    config = Settings(access_seconds=60, auth_per_account=1, auth_per_instance=2)
    key = secrets.token_bytes(32)
    service = Security(key, config)
    principal = Principal(uuid4(), uuid4())
    end = datetime.now(UTC) + timedelta(hours=1)
    token = service.issue(principal, end)
    claims = jwt.decode(token, key, algorithms=["HS256"], audience="local-api")
    assert claims["exp"] - claims["iat"] == 60
    assert service.decode("Bearer " + token) == principal
    with pytest.raises(Fault):
        service.decode("Bearer " + Security(key).issue(principal, end))
    clock = Mock(monotonic=Mock(return_value=100))
    monkeypatch.setattr("auth.security.time", clock)
    service.throttle("alice")
    with pytest.raises(Fault):
        service.throttle("alice")
    service.throttle("bob")
    with pytest.raises(Fault):
        service.throttle("charlie")
    clock.monotonic.return_value = 160
    service.throttle("alice")


def test_remaining_session_caps_refresh_and_access():
    security = Mock(config=Settings(access_seconds=120))
    service = Accounts(Mock(), security)
    end = datetime.now(UTC) + timedelta(seconds=25)
    pair = asyncio.run(service.pair(AsyncMock(), Principal(uuid4(), uuid4()), end))
    assert 0 < pair.seconds == pair.access_seconds <= 25


def test_run_budget_and_deadline(monkeypatch, tmp_path):
    pool = execution.Pool(Settings(runs_per_minute=1, execution_seconds=2))
    slot = pool.reserve()
    assert slot and pool.reserve() is None
    monkeypatch.setattr(execution, "GATE", tmp_path / "missing")
    timeout = Mock(wraps=asyncio.timeout)
    monkeypatch.setattr(execution, "asyncio", Mock(timeout=timeout))
    assert asyncio.run(pool.dispatch(slot))["error"] == "transport"
    timeout.assert_called_once_with(2)


def test_pool_options_preserve_peer_and_no_overflow(monkeypatch):
    engine = Mock()
    monkeypatch.setattr(database, "create_async_engine", engine)
    monkeypatch.setattr(database, "async_sessionmaker", Mock())
    monkeypatch.setattr(database, "os", Mock(getuid=lambda: 10001, getenv=lambda _: None))
    config = Settings(
        db_pool_size=2, db_pool_wait_seconds=3, db_connect_seconds=4,
        db_statement_ms=2000, db_lock_ms=500,
    )
    database.Database(config)
    url = engine.call_args.args[0]
    assert url.username == "doctor_app" and url.password is None
    assert url.query["host"] == "/var/run/postgresql"
    options = engine.call_args.kwargs
    assert options["max_overflow"] == 0 and options["hide_parameters"]
    assert options["pool_size"] == 2 and options["pool_timeout"] == 3
    assert options["connect_args"] == {
        "connect_timeout": 4,
        "options": "-c timezone=UTC -c statement_timeout=2000 -c lock_timeout=500",
    }


def test_readiness_uses_configured_deadline(monkeypatch):
    timeout = Mock(wraps=asyncio.timeout)
    monkeypatch.setattr(execution, "asyncio", Mock(timeout=timeout))
    monkeypatch.setattr(execution, "settings", Settings(probe_ms=250))
    monkeypatch.setattr(execution, "GATE", Mock(read_text=Mock(return_value="boots")))
    monkeypatch.setattr(execution, "probe", AsyncMock(return_value="boots"))
    assert asyncio.run(execution.ready())
    timeout.assert_called_once_with(0.25)
