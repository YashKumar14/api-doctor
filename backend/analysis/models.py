"""Closed, immutable projections for the diagnosis boundary."""

from typing import Literal
from uuid import UUID

from contracts.schema import Kind
from pydantic import Field
from storage.codec import Name, Strict
from storage.history import Result

HttpClass = Literal["informational", "success", "redirect", "client_error", "server_error"]
Issue = Literal[
    "authentication", "permission", "route", "conflict", "rate_limit",
    "client", "server", "redirect", "status", "invalid_json", "missing_schema",
    "undocumented_status", "schema", "required_field", "missing_field", "field", "latency", "withheld",
]


class Signal(Strict):
    index: int = Field(ge=0, lt=128)
    issue: Issue


class Observation(Result):
    kind: Literal["status", "schema", "field", "latency"]
    pointer: Literal["/id", "/quantity", "/code"] | None = None
    issue: Issue
    passed: Literal[False] = False


class Excerpt(Strict):
    status: int = Field(ge=100, le=599)
    httpClass: HttpClass
    documented: bool
    responseType: Kind | None
    required: tuple[Name, ...]


class Diagnosis(Strict):
    runId: UUID
    source: Literal["mock", "fallback"]
    observations: tuple[Observation, ...] = Field(min_length=1, max_length=128)
    contractExcerpt: Excerpt
    hypotheses: tuple[str, ...] = Field(min_length=1, max_length=3)
    nextSteps: tuple[str, ...] = Field(min_length=1, max_length=3)
