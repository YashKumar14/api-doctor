import asyncio
import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import execution
import pytest
import yaml
from pydantic import ValidationError
from storage.access import Scope
from storage.bootstrap import REVISION, SEED
from storage.codec import Contract, Input, Latency, project
from storage.database import Database, StorageFailure
from storage.history import Result, Run, changed, typed_equal
from storage.schema import metadata
from storage.services import HistoryUnconfirmed, Storage


def test_baseline():
    assert len(metadata.tables) == 17
    for table in metadata.tables.values():
        assert table.primary_key.name
        for key in table.foreign_keys:
            assert key.ondelete == key.onupdate == "RESTRICT"


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ({"reason": "missing", "actual": None}, {"actual": None}, True),
        ({"reason": "withheld", "actual": None}, {"actual": 42}, False),
        ({"actual": 1}, {"actual": 2}, True),
        ({"actual": {"id": 1}}, {"actual": {"id": True}}, True),
        ({"actual": [1, 2]}, {"actual": [1, 2]}, False),
    ],
)
def test_observations(before, after, expected):
    def result(values):
        return Result(index=0, passed=False, expected=0, **values)

    assert changed(result(before), result(after)) is expected
    assert changed(result(after), result(before)) is expected
    assert not typed_equal([True], [1])


def test_codec():
    reference = {"$ref": "#/components/schemas/Item"}
    doc = {
        "openapi": "3.0.3",
        "info": {"title": "demo", "version": "1"},
        "components": {
            "schemas": {"Item": {"type": "integer", "minimum": 0, "maximum": 9}}
        },
        "paths": {
            "/items": {
                "post": {
                    "responses": {
                        "200": {
                            "description": "secret-marker",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": reference,
                                            "quantity": reference.copy(),
                                        },
                                    }
                                }
                            },
                        }
                    }
                }
            }
        },
    }
    snapshots = project(json.dumps(doc).encode(), "application/json")
    assert snapshots == project(yaml.safe_dump(doc).encode(), "application/yaml")
    assert "secret-marker" not in snapshots[0].model_dump_json()
    contract = snapshots[0].contract
    assert len(contract.nodes) == 2 and contract.nodes[0].maximum == 9
    assert contract.nodes[1].properties == {"id": 0, "quantity": 0}
    with pytest.raises(ValueError):
        project(
            json.dumps(doc).replace("quantity", "password").encode(), "application/json"
        )


def test_bad_graph_and_inputs():
    data = Contract.model_validate(SEED).model_dump()
    data["nodes"][1]["properties"]["id"] = 1
    with pytest.raises(ValidationError):
        Contract.model_validate(data)
    assert Input(body={"quantity": 0}).body == {"quantity": 0}
    with pytest.raises(ValidationError):
        Input.model_validate({"headers": {"Authorization": "secret-marker"}})
    with pytest.raises(ValidationError):
        Input.model_validate({"body": {"code": "secret-marker"}})


def test_threshold(monkeypatch, tmp_path):
    gate = tmp_path / "gate"
    gate.write_text(str(uuid4()))
    monkeypatch.setattr(execution, "GATE", gate)
    monkeypatch.setattr(execution, "exchange", AsyncMock(side_effect=TimeoutError))
    clock = iter([0, 1000001])
    monkeypatch.setattr(execution.time, "monotonic_ns", lambda: next(clock))
    response = asyncio.run(execution.Pool().dispatch(execution.SLOTS[0]))
    assert response["elapsed_us"] == 1001
    check = Latency(kind="latency", maxMs=1)
    assert check.accepts(1000) and not check.accepts(1001)
    assert not gate.exists()


def test_write_failure_never_retries():
    from unittest.mock import Mock

    database = Mock(spec=Database)
    database.transaction.side_effect = StorageFailure()
    run = Run(
        id=uuid4(),
        created_at=datetime.now(UTC),
        revision_id=REVISION,
        status=200,
        elapsed_us=0,
        results=[],
    )
    with pytest.raises(HistoryUnconfirmed) as exc:
        asyncio.run(Storage(database, Scope(uuid4(), uuid4())).record(run))
    assert exc.value.run_id == run.id
    database.transaction.assert_called_once()
