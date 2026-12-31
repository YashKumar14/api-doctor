"""Providers rank existing evidence. Only application-owned text reaches the UI."""

import asyncio
from typing import Literal, Protocol

from pydantic import Field, ValidationError
from storage.codec import Strict

from .models import Issue, Signal

GUIDANCE: dict[Issue, tuple[str, str]] = {
    "authentication": (
        "The fixture may require a different authentication state.",
        "Check the documented authentication requirement without copying credentials.",
    ),
    "permission": (
        "The fixture may deny this operation for the selected scenario.",
        "Compare the fixture's access rules with the expected status.",
    ),
    "route": (
        "The selected resource or route may be absent.",
        "Check the pinned method, path and synthetic resource identifier.",
    ),
    "conflict": (
        "The resource state may conflict with the requested change.",
        "Inspect the synthetic fixture state before attempting another write.",
    ),
    "rate_limit": (
        "A request quota may have been reached.",
        "Check the documented quota and recent run times before retrying manually.",
    ),
    "client": (
        "The fixture may have rejected the input.",
        "Compare required fields, types and bounds with the intended test case.",
    ),
    "server": (
        "The fixture handler may have encountered an internal failure.",
        "Inspect sanitized fixture logs for the selected operation and run time.",
    ),
    "redirect": (
        "The route may have moved.",
        "Compare the pinned route with the registry. Do not follow redirects.",
    ),
    "status": (
        "The expected status may belong to another scenario.",
        "Compare the status assertion with the documented response codes.",
    ),
    "invalid_json": (
        "The response serializer may have emitted non-JSON content.",
        "Inspect the fixture's JSON serialization and response media type.",
    ),
    "missing_schema": (
        "The response definition may omit its JSON schema.",
        "Inspect the application/json schema for the returned status.",
    ),
    "undocumented_status": (
        "The response may belong to an undocumented scenario.",
        "Check the pinned OpenAPI response map for this status.",
    ),
    "schema": (
        "The response shape may have diverged from the pinned contract.",
        "Compare the response type and required properties with the fixture serializer.",
    ),
    "required_field": (
        "The fixture serializer may have skipped a required response property.",
        "Compare the missing pointer with the required list for this status.",
    ),
    "missing_field": (
        "The fixture may have omitted a property or the pointer may be outdated.",
        "Check the failed JSON Pointer against the pinned response definition.",
    ),
    "field": (
        "The field value or type may have changed.",
        "Compare the two typed values at the failed JSON Pointer.",
    ),
    "latency": (
        "Local fixture or IPC delay may exceed the test budget.",
        "Compare elapsed time with the threshold and inspect local worker load.",
    ),
    "withheld": (
        "The available evidence is insufficient to isolate a cause.",
        "Inspect the assertion definition without exposing withheld data.",
    ),
}


class ProviderUnavailable(Exception):
    """Adapters translate expected operational failures to this error."""


class DiagnosisProvider(Protocol):
    async def rank(self, signals: tuple[Signal, ...]) -> bytes:
        """Return a small JSON selection of failed check indices."""


class Selection(Strict):
    indices: tuple[int, ...] = Field(min_length=1, max_length=3)


class MockProvider:
    async def rank(self, signals: tuple[Signal, ...]) -> bytes:
        first: dict[Issue, int] = {}
        for signal in signals:
            first.setdefault(signal.issue, signal.index)
        return Selection(indices=tuple(first.values())[:3]).model_dump_json().encode()


async def select_signals(
    provider: DiagnosisProvider, signals: tuple[Signal, ...]
) -> tuple[Literal["mock", "fallback"], tuple[Signal, ...]]:
    available = {signal.index: signal for signal in signals}
    try:
        async with asyncio.timeout(1):
            raw = await provider.rank(signals)
        if not isinstance(raw, bytes) or len(raw) > 512:
            raise ProviderUnavailable
        indices = Selection.model_validate_json(raw).indices
        if len(set(indices)) != len(indices) or not set(indices).issubset(available):
            raise ProviderUnavailable
        return "mock", tuple(available[i] for i in indices)
    except (ProviderUnavailable, TimeoutError, ValidationError):
        return "fallback", signals[:1]
