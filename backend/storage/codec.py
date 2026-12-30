"""B2 normalized operations. Only reviewed synthetic vocabulary crosses storage."""

from typing import Literal, Self

from contracts import Operation, parse_contract
from contracts.schema import Kind, Schema
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        frozen=True,
        allow_inf_nan=False,
        hide_input_in_errors=True,
    )


Name = Literal["id", "quantity", "code", "items"]
Word = Literal["ok", "invalid", "not_found", "full", "compact"]
Value = int | float | bool | Word | None


class Node(Strict):
    type: Kind
    properties: dict[Name, int]
    required: list[Name]
    items: int | None
    enum: list[int | float | bool | Word]
    minimum: int | float | None
    maximum: int | float | None

    @model_validator(mode="after")
    def shape(self) -> Self:
        if self.type != "object" and (self.properties or self.required):
            raise ValueError("Invalid object node")
        if (self.type == "array") != (self.items is not None):
            raise ValueError("Invalid array node")
        if self.minimum is not None or self.maximum is not None:
            if self.type not in ("integer", "number"):
                raise ValueError("Unexpected numeric bound")
            if (
                self.minimum is not None
                and self.maximum is not None
                and self.minimum > self.maximum
            ):
                raise ValueError("Invalid numeric bounds")
        if self.required != sorted(set(self.required)):
            raise ValueError("Noncanonical required keys")
        return self


class Response(Strict):
    status: int = Field(ge=100, le=599)
    schema_id: int | None


class Contract(Strict):
    nodes: list[Node] = Field(max_length=10000)
    request: int | None
    body_required: bool
    responses: list[Response] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def graph(self) -> Self:
        # Postorder numbering permits only backward references. Count expanded costs
        # without materializing shared subtrees.
        costs: list[tuple[int, int]] = []
        for i, node in enumerate(self.nodes):
            children = list(node.properties.values())
            if node.items is not None:
                children.append(node.items)
            if (
                any(k < 0 or k >= i for k in children)
                or not set(node.required) <= node.properties.keys()
            ):
                raise ValueError("Invalid schema edge")
            size = 1 + sum(costs[k][0] for k in children)
            depth = 1 + max((costs[k][1] for k in children), default=0)
            if size > 10000 or depth > 32:
                raise ValueError("Schema limit")
            costs.append((size, depth))
        statuses = [response.status for response in self.responses]
        if statuses != sorted(set(statuses)) or (
            self.request is None and self.body_required
        ):
            raise ValueError("Invalid contract")
        roots = [self.request, *(r.schema_id for r in self.responses)]
        ids = [k for k in roots if k is not None]
        if (
            any(k < 0 or k >= len(costs) for k in ids)
            or sum(costs[k][0] for k in ids) > 10000
        ):
            raise ValueError("Invalid schema roots")
        return self


class Snapshot(Strict):
    method: Literal["GET", "POST"]
    path: Literal["/items/1", "/items"]
    contract: Contract


def encode(operation: Operation) -> Snapshot:
    ids: dict[int, int] = {}
    nodes: list[Node] = []

    def visit(schema: Schema | None) -> int | None:
        if schema is None:
            return None
        key = id(schema)
        if key not in ids:
            node = Node.model_validate(
                {
                    "type": schema.type,
                    "properties": {k: visit(v) for k, v in schema.properties},
                    "required": sorted(schema.required),
                    "items": visit(schema.items),
                    "enum": list(schema.enum),
                    "minimum": schema.minimum,
                    "maximum": schema.maximum,
                }
            )
            ids[key] = len(nodes)
            nodes.append(node)
        return ids[key]

    request = visit(operation.request)
    responses = [Response(status=s, schema_id=visit(v)) for s, v in operation.responses]
    return Snapshot.model_validate(
        {
            "method": operation.method,
            "path": operation.path,
            "contract": Contract(
                nodes=nodes,
                request=request,
                body_required=operation.body_required,
                responses=responses,
            ),
        }
    )


def project(raw: bytes, media_type: str) -> list[Snapshot]:
    snapshots = [encode(op) for op in parse_contract(raw, media_type)]
    if sum(len(s.model_dump_json().encode()) for s in snapshots) > 1048576:
        raise ValueError("Contract storage limit")
    return snapshots


class Input(Strict):
    path: dict[str, Value] = Field(default_factory=dict, max_length=0)
    query: dict[Literal["verbose"], bool] = Field(default_factory=dict)
    headers: dict[Literal["X-Demo-Mode"], Literal["compact", "full"]] = Field(
        default_factory=dict
    )
    body: dict[Name, Value] | None = None


class Status(Strict):
    kind: Literal["status"]
    equals: int = Field(ge=100, le=599)


class FieldCheck(Strict):
    kind: Literal["field"]
    pointer: Literal["/id", "/quantity", "/code"]
    equals: Value


class SchemaCheck(Strict):
    kind: Literal["schema"]


class Latency(Strict):
    kind: Literal["latency"]
    maxMs: int = Field(ge=0, le=5000)

    def accepts(self, elapsed_us: int) -> bool:
        return 0 <= elapsed_us <= self.maxMs * 1000


class Draft(Strict):
    input: Input
    checks: list[Status | FieldCheck | SchemaCheck | Latency] = Field(max_length=128)
