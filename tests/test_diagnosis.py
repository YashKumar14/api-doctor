import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from analysis import diagnose
from analysis.models import Diagnosis, Signal
from analysis.provider import ProviderUnavailable
from storage.bootstrap import CASE, LOCAL, OP, REVISION, SEED, SPEC
from storage.codec import (
    Contract,
    Draft,
    FieldCheck,
    Input,
    Latency,
    SchemaCheck,
    Snapshot,
    Status,
)
from storage.history import Result, Run
from storage.repositories import Revision


def failure(check, *, status=200, expected=1, actual=None, reason="mismatch"):
    snapshot = Snapshot(
        method="GET", path="/items/1", contract=Contract.model_validate(SEED)
    )
    revision = Revision(
        REVISION, CASE, OP, SPEC, 1, Draft(input=Input(), checks=[check]), snapshot
    )
    result = Result(index=0, passed=False, expected=expected, actual=actual, reason=reason)
    run = Run(
        id=uuid4(), revision_id=REVISION, created_at=datetime.now(UTC),
        elapsed_us=3000, status=status, results=[result],
    )
    return run, revision


@pytest.mark.parametrize(
    "status,issue",
    [
        (101, "status"), (201, "status"), (307, "redirect"), (400, "client"),
        (401, "authentication"), (403, "permission"), (404, "route"),
        (409, "conflict"), (422, "client"), (429, "rate_limit"), (503, "server"),
    ],
)
def test_http_classification(status, issue):
    run, revision = failure(
        Status(kind="status", equals=200), status=status, expected=200, actual=status
    )
    result = asyncio.run(diagnose(run, revision))
    assert result.observations[0].issue == issue
    assert result.observations[0].actual == status
    assert result.observations[0].expected == 200
    assert result.contractExcerpt.status == status
    assert result.source == "mock" and result.nextSteps and result.hypotheses
    assert result == Diagnosis.model_validate_json(result.model_dump_json())
    assert result == asyncio.run(diagnose(run, revision))
    assert run.verdict == "fail"


@pytest.mark.parametrize(
    "status,reason,issue",
    [
        (200, "mismatch", "schema"), (200, "invalid_json", "invalid_json"),
        (500, "missing_schema", "undocumented_status"),
    ],
)
def test_schema_uses_actual_status(status, reason, issue):
    run, revision = failure(SchemaCheck(kind="schema"), status=status, reason=reason)
    result = asyncio.run(diagnose(run, revision))
    assert result.observations[0].issue == issue
    excerpt = result.contractExcerpt
    assert excerpt.documented == (status == 200)
    assert excerpt.required == (("id", "quantity") if status == 200 else ())
    assert excerpt.httpClass == ("success" if status == 200 else "server_error")


def test_documented_response_without_schema():
    run, revision = failure(SchemaCheck(kind="schema"), status=204, reason="missing_schema")
    contract = Contract.model_validate({
        **SEED, "responses": [{"status": 204, "schema_id": None}],
    })
    snapshot = Snapshot(method="GET", path="/items/1", contract=contract)
    result = asyncio.run(diagnose(run, replace(revision, snapshot=snapshot)))
    assert result.contractExcerpt.documented
    assert result.contractExcerpt.responseType is None
    assert result.observations[0].issue == "missing_schema"


@pytest.mark.parametrize(
    "pointer,reason,issue",
    [
        ("/quantity", "missing", "required_field"),
        ("/code", "missing", "missing_field"),
        ("/quantity", "mismatch", "field"),
        ("/quantity", "withheld", "withheld"),
    ],
)
def test_project_only_failed_checks(pointer, reason, issue):
    run, revision = failure(FieldCheck(kind="field", pointer=pointer, equals=1), reason=reason)
    revision.draft.checks.append(Status(kind="status", equals=200))
    run.results.append(Result(index=1, passed=True, expected=200, actual=200))
    provider = AsyncMock()
    provider.rank.return_value = b'{"indices":[0]}'
    result = asyncio.run(diagnose(run, revision, provider))
    provider.rank.assert_awaited_once_with((Signal(index=0, issue=issue),))
    assert len(result.observations) == 1
    fact = result.observations[0]
    assert fact.pointer == pointer and fact.reason == reason
    assert fact.expected == (None if reason == "withheld" else 1)
    assert fact.actual is None


def test_redaction_omits_payloads_and_withheld_values():
    run, revision = failure(
        FieldCheck(kind="field", pointer="/id", equals=1),
        expected=123456789, actual=987654321, reason="withheld",
    )
    marker = "SYNTHETIC_SECRET"
    # Simulate tainted upstream objects. No request, body or hidden value may escape.
    run = run.model_copy(update={"safe_body": {"code": marker}})
    draft = revision.draft.model_copy(update={"input": {"headers": {"Cookie": marker}}})
    provider = AsyncMock()
    provider.rank.return_value = b'{"indices":[0]}'
    result = asyncio.run(diagnose(run, replace(revision, draft=draft), provider))
    payload = result.model_dump_json() + repr(provider.rank.await_args)
    for value in [marker, "123456789", "987654321", "Cookie"]:
        assert value not in payload
    assert str(run.id) not in repr(provider.rank.await_args)


@pytest.mark.parametrize(
    "reply",
    [
        b'{"indices":[1]}', b'{"indices":[0,0]}', b'{"indices":[]}',
        b'{"indices":[true]}', b'{"indices":["0"]}', b'{"indices":[0],"verdict":"pass"}',
        b'{"indices":[0],"action":"SECRET"}', b'not JSON', b' ' * 513,
        TimeoutError(), ProviderUnavailable(),
    ],
)
def test_invalid_provider_keeps_evidence(reply):
    run, revision = failure(Latency(kind="latency", maxMs=1), actual=3)
    provider = AsyncMock()
    if isinstance(reply, Exception):
        provider.rank.side_effect = reply
    else:
        provider.rank.return_value = reply
    result = asyncio.run(diagnose(run, revision, provider))
    assert result.source == "fallback"
    assert result.observations[0].issue == "latency"
    assert "threshold" in result.nextSteps[0]
    assert "SECRET" not in result.model_dump_json()
    assert run.verdict == "fail"


@pytest.mark.parametrize("case", ["pass", "error", "unchecked", "revision", "count", "index"])
def test_ineligible_or_misaligned_runs_never_call_provider(case):
    run, revision = failure(SchemaCheck(kind="schema"))
    if case == "pass":
        run.results[0] = run.results[0].model_copy(update={"passed": True})
    elif case == "error":
        run = run.model_copy(update={"status": None, "error": "timeout", "results": []})
    elif case == "unchecked":
        run.results.clear()
    elif case == "revision":
        revision = replace(revision, id=LOCAL)
    elif case == "count":
        revision.draft.checks.clear()
    else:
        run.results[0] = run.results[0].model_copy(update={"index": 1})
    provider = AsyncMock()
    with pytest.raises(ValueError):
        asyncio.run(diagnose(run, revision, provider))
    provider.rank.assert_not_awaited()


def test_guidance_is_bounded_but_every_failed_check_remains_visible():
    run, revision = failure(
        Status(kind="status", equals=201), expected=201, actual=200
    )
    extra = [
        (Status(kind="status", equals=204), 204, 200, "mismatch"),
        (FieldCheck(kind="field", pointer="/quantity", equals=1), 1, None, "missing"),
        (SchemaCheck(kind="schema"), True, False, "mismatch"),
        (Latency(kind="latency", maxMs=1), 1, 3, "mismatch"),
    ]
    for index, (check, expected, actual, reason) in enumerate(extra, 1):
        revision.draft.checks.append(check)
        run.results.append(
            Result(
                index=index,
                passed=False,
                expected=expected,
                actual=actual,
                reason=reason,
            )
        )
    before = run.model_dump_json()
    result = asyncio.run(diagnose(run, revision))
    assert [fact.index for fact in result.observations] == list(range(5))
    assert len(result.hypotheses) == len(result.nextSteps) == 3
    for index, hypothesis, action in zip(
        (0, 2, 3), result.hypotheses, result.nextSteps, strict=True
    ):
        assert hypothesis.startswith(f"Check {index}:")
        assert action.startswith(f"Check {index}:")
    assert run.model_dump_json() == before
