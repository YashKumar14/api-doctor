import asyncio
import stat
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import api
import execution
import fixture
import protocol
import pytest
import yaml
from fastapi.testclient import TestClient
from protocol import LIMIT, Job, Ready, read

BASE = "http://127.0.0.1:8000"
client = TestClient(api.app, base_url=BASE, headers={"origin": BASE})
url = "/api/v1/runs"
job = {"revisionId": str(api.SEED), "variant": "normal"}


def test_locked(monkeypatch, tmp_path):
    monkeypatch.setattr(execution, "GATE", tmp_path / "absent")
    assert not client.get("/api/v1/seed").json()["enabled"]
    assert client.post(url, json=job).status_code == 503


def test_boundaries():
    assert (
        client.post(
            url, json=job, headers={"origin": "https://other.invalid"}
        ).status_code
        == 403
    )
    assert (
        client.post(url, json=job, headers={"host": "other.invalid"}).status_code == 403
    )
    response = client.post(url, json={**job, "url": "sensitive-marker"})
    assert response.status_code == 422 and "sensitive-marker" not in response.text
    assert (
        client.post(
            url, content=b"x" * 65537, headers={"content-type": "application/json"}
        ).status_code
        == 413
    )


@pytest.mark.parametrize("failure", [False, True])
def test_api_to_fixture(monkeypatch, tmp_path, failure):
    async def approved():
        return True

    async def substitute(slot, action, boot):
        assert action == "item1"
        if failure:
            raise ConnectionError
        return await fixture.execute()

    monkeypatch.setattr(api, "ready", approved)
    monkeypatch.setattr(execution, "exchange", substitute)
    monkeypatch.setattr(execution, "GATE", tmp_path / "gate")
    execution.GATE.write_text(f"{api.SEED},{api.SEED}")
    response = client.post(url, json=job)
    assert response.status_code == 201
    run = response.json()
    assert client.get(url + "/" + run["id"]).json() == run
    assert run["elapsedMs"] >= 0
    if failure:
        assert run["status"] is None and run["error"] == "transport"
    else:
        assert run["status"] == 200 and run["safeBody"] == {"id": 1, "quantity": 2}
        assert run["verdict"] == "unchecked"


def test_capacity():
    pool = execution.Pool()
    assert pool.reserve() and pool.reserve() and pool.reserve() is None
    pool = execution.Pool()
    for _ in range(30):
        pool.free.add(pool.reserve())
    assert pool.reserve() is None


def test_frame_limit():
    async def exercise():
        reader = asyncio.StreamReader()
        reader.feed_data((LIMIT + 1).to_bytes(4, "big"))
        with pytest.raises(ValueError):
            await read(reader, Job)

    asyncio.run(exercise())


def test_compose():
    config = yaml.safe_load(Path("compose.yaml").read_text())
    services = config["services"]
    # Docker Desktop suppresses published ports on internal-only networks.
    assert not config["networks"]["local"].get("internal", False)
    assert services["api"]["networks"] == ["local"]
    assert services["api"]["cap_drop"] == ["ALL"]
    assert services["api"]["read_only"]
    for name in ["first", "second"]:
        worker = services[name]
        assert worker["network_mode"] == "none" and worker["cap_drop"] == ["ALL"]
        assert worker["volumes"] == [name + ":/slot"] and worker["read_only"]
    assert services["api"]["ports"] == ["127.0.0.1:8000:8000"]


def test_restarted_worker_locks_send(monkeypatch, tmp_path):
    async def changed():
        return "first,new"

    monkeypatch.setattr(execution, "probe", changed)
    monkeypatch.setattr(execution, "GATE", tmp_path / "gate")
    execution.GATE.write_text("first,old")
    assert not asyncio.run(execution.ready())
    assert client.post(url, json=job).status_code == 503


@pytest.mark.parametrize(
    ("mode", "uid", "duplicate", "expected"),
    [
        (stat.S_IFSOCK | 0o600, 10001, False, True),
        (stat.S_IFREG | 0o600, 10001, False, False),
        (stat.S_IFSOCK | 0o660, 10001, False, False),
        (stat.S_IFSOCK | 0o600, 10002, False, False),
        (stat.S_IFSOCK | 0o600, 10001, True, False),
    ],
)
def test_socket_gate(monkeypatch, tmp_path, mode, uid, duplicate, expected):
    slots = (Mock(), Mock())
    for slot in slots:
        slot.lstat.return_value = Mock(st_mode=mode, st_uid=uid)
    first = uuid4()
    boots = [first, first if duplicate else uuid4()]
    replies = [Ready(boot=boot, isolated=True) for boot in boots]
    gate = tmp_path / "gate"
    gate.write_text(",".join(map(str, boots)))
    monkeypatch.setattr(execution, "GATE", gate)
    monkeypatch.setattr(execution, "SLOTS", slots)
    monkeypatch.setattr(execution, "os", Mock(getuid=lambda: 10001))
    monkeypatch.setattr(execution, "exchange", AsyncMock(side_effect=replies))
    assert asyncio.run(execution.ready()) is expected


def test_probe_exchange_closes_socket(monkeypatch):
    async def exercise():
        reply = Ready(boot=uuid4(), isolated=True)
        payload = reply.model_dump_json().encode()
        reader = asyncio.StreamReader()
        reader.feed_data(len(payload).to_bytes(4, "big") + payload)
        writer = Mock(drain=AsyncMock(), wait_closed=AsyncMock())
        connect = AsyncMock(return_value=(reader, writer))
        monkeypatch.setattr(asyncio, "open_unix_connection", connect, raising=False)
        assert await protocol.exchange("/slot/worker.sock", "probe") == reply
        frame = writer.write.call_args.args[0]
        assert int.from_bytes(frame[:4], "big") == len(frame[4:])
        assert Job.model_validate_json(frame[4:]).action == "probe"
        writer.close.assert_called_once()
        writer.wait_closed.assert_awaited_once()

    asyncio.run(exercise())
