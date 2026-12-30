"""Decode one UTF-8 document without YAML object construction."""

import json
import math
import re

import yaml
from yaml.events import MappingStartEvent, ScalarEvent, SequenceStartEvent

MAX_BYTES = 1 << 20
MAX_DEPTH = 32


class ContractError(ValueError):
    pass


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError("duplicate key")
        result[key] = value
    return result


def scalar(event):
    value = event.value
    if event.style:
        return value
    if value.lower() in {".nan", ".inf", "-.inf", "+.inf"}:
        raise ContractError("nonfinite number")
    if value in ("", "~", "null", "Null", "NULL"):
        return None
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    if re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?", value):
        return json.loads(value)
    return value


def yaml_value(events, event, depth=0):
    if getattr(event, "anchor", None) or getattr(event, "tag", None):
        raise ContractError("YAML anchors, aliases and tags forbidden")
    if isinstance(event, ScalarEvent):
        return scalar(event)
    if depth >= MAX_DEPTH:
        raise ContractError("nesting exceeds 32")
    if isinstance(event, SequenceStartEvent):
        items = []
        while not isinstance(child := next(events), yaml.events.SequenceEndEvent):
            items.append(yaml_value(events, child, depth + 1))
        return items
    if isinstance(event, MappingStartEvent):
        result = {}
        while not isinstance(key := next(events), yaml.events.MappingEndEvent):
            if not isinstance(key, ScalarEvent) or key.tag or key.anchor or key.value == "<<":
                raise ContractError("invalid YAML key")
            if key.value in result:
                raise ContractError("duplicate key")
            result[key.value] = yaml_value(events, next(events), depth + 1)
        return result
    raise ContractError("invalid YAML document")


def check_json_depth(text):
    # Bound nesting before the JSON decoder allocates nested containers.
    depth = 0
    quoted = escaped = False
    for char in text:
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise ContractError("nesting exceeds 32")
        elif not quoted and char in "]}":
            depth -= 1
            if depth < 0:
                raise ContractError("malformed document")


def check(value, depth=0):
    if isinstance(value, (dict, list)):
        if depth >= MAX_DEPTH:
            raise ContractError("nesting exceeds 32")
        for child in value.values() if isinstance(value, dict) else value:
            check(child, depth + 1)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ContractError("nonfinite number")
    elif isinstance(value, str):
        value.encode("utf-8")
    if isinstance(value, dict):
        for key in value:
            key.encode("utf-8")
        if "$ref" in value and (
            not isinstance(value["$ref"], str)
            or not re.fullmatch(r"#/components/schemas/[A-Za-z0-9_.-]+", value["$ref"])
        ):
            raise ContractError("only local schema references allowed")


def decode(raw: bytes, media_type: str):
    if len(raw) > MAX_BYTES:
        raise ContractError("document exceeds 1 MiB")
    try:
        text = raw.decode("utf-8")
        if media_type == "application/json":
            check_json_depth(text)
            value = json.loads(text, object_pairs_hook=unique)
        elif media_type == "application/yaml":
            events = yaml.parse(text, Loader=yaml.BaseLoader)
            next(events)  # stream start
            start = next(events)
            if not isinstance(start, yaml.events.DocumentStartEvent) or start.tags:
                raise ContractError("invalid YAML document")
            value = yaml_value(events, next(events))
            next(events)  # document end
            if not isinstance(next(events), yaml.events.StreamEndEvent):
                raise ContractError("expected one document")
        else:
            raise ContractError("unsupported media type")
        check(value)
        return value
    except ContractError:
        raise
    except (ValueError, OverflowError, RecursionError, StopIteration, yaml.YAMLError):
        raise ContractError("malformed document") from None
