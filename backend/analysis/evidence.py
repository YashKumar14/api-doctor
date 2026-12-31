"""Explain existing deterministic failures without re-evaluating assertions."""

from storage.codec import Contract, FieldCheck, Latency, SchemaCheck, Status
from storage.history import Result, Run
from storage.repositories import Revision

from .models import Excerpt, HttpClass, Issue, Observation

HTTP_CLASSES: tuple[HttpClass, ...] = (
    "informational", "success", "redirect", "client_error", "server_error"
)
HTTP_ISSUES: dict[int, Issue] = {
    401: "authentication",
    403: "permission",
    404: "route",
    409: "conflict",
    429: "rate_limit",
}
FAMILIES: dict[int, Issue] = {3: "redirect", 4: "client", 5: "server"}


def excerpt(contract: Contract, status: int) -> Excerpt:
    response = next((r for r in contract.responses if r.status == status), None)
    key = response.schema_id if response else None
    node = contract.nodes[key] if key is not None else None
    return Excerpt(
        status=status,
        httpClass=HTTP_CLASSES[status // 100 - 1],
        documented=response is not None,
        responseType=node.type if node else None,
        required=tuple(node.required) if node else (),
    )


def classify(
    check: Status | FieldCheck | Latency | SchemaCheck,
    result: Result,
    contract: Excerpt,
) -> Issue:
    if result.reason == "withheld":
        return "withheld"
    if isinstance(check, Status):
        return HTTP_ISSUES.get(
            contract.status, FAMILIES.get(contract.status // 100, "status")
        )
    if isinstance(check, Latency):
        return "latency"
    if isinstance(check, FieldCheck):
        if result.reason != "missing":
            return "field"
        if check.pointer[1:] in contract.required:
            return "required_field"
        return "missing_field"
    if result.reason == "invalid_json":
        return "invalid_json"
    if not contract.documented:
        return "undocumented_status"
    if contract.responseType is None or result.reason == "missing_schema":
        return "missing_schema"
    return "schema"


def observe(
    check: Status | FieldCheck | Latency | SchemaCheck,
    result: Result,
    contract: Excerpt,
) -> Observation:
    issue = classify(check, result, contract)
    # Reuse the storage allowlist. Drop both sides when evidence was withheld.
    hidden = issue == "withheld"
    return Observation(
        index=result.index,
        kind=check.kind,
        pointer=check.pointer if isinstance(check, FieldCheck) else None,
        issue=issue,
        expected=None if hidden else result.expected,
        actual=None if hidden or result.reason == "missing" else result.actual,
        reason=result.reason,
    )


def project(run: Run, revision: Revision) -> tuple[Excerpt, tuple[Observation, ...]]:
    checks = revision.draft.checks
    if (
        run.verdict != "fail"
        or run.status is None
        or run.revision_id != revision.id
        or len(run.results) != len(checks)
        or any(r.index != i for i, r in enumerate(run.results))
    ):
        raise ValueError("Expected a failed run and its complete pinned revision")
    contract = excerpt(revision.snapshot.contract, run.status)
    failures = tuple(
        observe(check, result, contract)
        for check, result in zip(checks, run.results, strict=True)
        if not result.passed
    )
    return contract, failures
