"""Compile the supported schema subset into a shared immutable tree."""

import re
from dataclasses import dataclass
from typing import Literal

from .loader import MAX_DEPTH, ContractError

MAX_NODES = 10_000
Scalar = int | float | str | bool
Kind = Literal["integer", "number", "boolean", "string", "object", "array"]
TYPES = {
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "string": (str,),
}


@dataclass(frozen=True, slots=True)
class Schema:
    type: Kind
    properties: tuple[tuple[str, "Schema"], ...] = ()
    required: frozenset[str] = frozenset()
    items: "Schema | None" = None
    enum: tuple[Scalar, ...] = ()
    minimum: int | float | None = None
    maximum: int | float | None = None


def pointer(base, key):
    return base + "/" + key.replace("~", "~0").replace("/", "~1")


def mapping(value, at):
    if not isinstance(value, dict):
        raise ContractError(f"{at}: expected mapping")
    return value


def fields(value, at, allowed):
    for key in mapping(value, at):
        if key not in allowed and not key.startswith("x-"):
            raise ContractError(f"{pointer(at, key)}: unsupported field")
    if "description" in value and not isinstance(value["description"], str):
        raise ContractError(f"{at}/description: expected text")


class Compiler:
    def __init__(self, definitions):
        self.definitions = mapping(definitions, "/components/schemas")
        self.cache: dict[str, tuple[Schema, int, int]] = {}
        self.active: set[str] = set()
        self.remaining = MAX_NODES
        for name in definitions:
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                raise ContractError("/components/schemas: invalid name")
            self.reference(name, "/components/schemas", 0)

    def charge(self, count):
        self.remaining -= count
        if self.remaining < 0:
            raise ContractError("expanded schemas exceed 10000 nodes")

    def reference(self, name, at, depth):
        if name not in self.definitions or name in self.active:
            raise ContractError(f"{at}: missing or recursive schema")
        if name in self.cache:
            schema, count, height = self.cache[name]
            if depth + height > MAX_DEPTH:
                raise ContractError(f"{at}: schema depth exceeds 32")
            self.charge(count)
            return schema, height
        self.active.add(name)
        before = self.remaining
        schema, height = self.compile(
            self.definitions[name], "/components/schemas/" + name, depth
        )
        self.active.remove(name)
        # Charge each occurrence, but never copy an expanded subtree.
        self.cache[name] = schema, before - self.remaining, height
        return schema, height

    def compile(self, value, at, depth=0):
        if depth >= MAX_DEPTH:
            raise ContractError(f"{at}: schema depth exceeds 32")
        mapping(value, at)
        if "$ref" in value:
            if len(value) != 1:
                raise ContractError(f"{at}: reference siblings forbidden")
            name = value["$ref"].rsplit("/", 1)[1]  # checked by decode
            schema, height = self.reference(name, at, depth + 1)
            return schema, height + 1

        self.charge(1)
        kind = value.get("type")
        common = {"type", "description", "title", "example"}
        if "title" in value and not isinstance(value["title"], str):
            raise ContractError(f"{at}/title: expected text")
        if kind == "object":
            fields(value, at, common | {"properties", "required"})
            props = mapping(value.get("properties", {}), at + "/properties")
            required = value.get("required", [])
            if (
                not isinstance(required, list)
                or ("required" in value and not required)
                or any(not isinstance(k, str) or k not in props for k in required)
                or len(set(required)) != len(required)
            ):
                raise ContractError(f"{at}/required: invalid property list")
            children = []
            height = 1
            for key, child in props.items():
                schema, size = self.compile(child, pointer(at + "/properties", key), depth + 1)
                children.append((key, schema))
                height = max(height, size + 1)
            return Schema(kind, tuple(sorted(children)), frozenset(required)), height
        if kind == "array":
            fields(value, at, common | {"items"})
            items, height = self.compile(value.get("items"), at + "/items", depth + 1)
            return Schema(kind, items=items), height + 1
        if not isinstance(kind, str) or kind not in TYPES:
            raise ContractError(f"{at}/type: unsupported or missing type")
        bounds = {"minimum", "maximum"} if kind in ("integer", "number") else set()
        fields(value, at, common | {"enum"} | bounds)
        for key in bounds:
            if key in value and type(value[key]) not in (int, float):
                raise ContractError(f"{at}/{key}: expected number")
        low, high = value.get("minimum"), value.get("maximum")
        if low is not None and high is not None and low > high:
            raise ContractError(f"{at}: inverted bounds")
        enum = value.get("enum", [])
        if (
            not isinstance(enum, list)
            or ("enum" in value and not enum)
            or any(type(item) not in TYPES[kind] for item in enum)
            or len(set(enum)) != len(enum)
        ):
            raise ContractError(f"{at}/enum: invalid scalar choices")
        return Schema(kind, enum=tuple(enum), minimum=low, maximum=high), 1
