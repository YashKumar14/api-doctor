"""Offline import only. A fixture identity never grants execution permission."""

import re
from dataclasses import dataclass
from typing import Literal

from .loader import ContractError, decode
from .schema import Compiler, Schema, fields, mapping, pointer

REGISTRY = {("GET", "/items/1"): "item1"}


@dataclass(frozen=True, slots=True)
class Operation:
    method: Literal["GET", "POST"]
    path: str
    fixture: str | None
    request: Schema | None
    body_required: bool
    responses: tuple[tuple[int, Schema | None], ...]


def _servers(value, at):
    servers = value.get("servers", [])
    if not isinstance(servers, list):
        raise ContractError(f"{at}/servers: expected list")
    for server in servers:
        fields(server, at + "/servers", {"url", "description"})
        if not isinstance(server.get("url"), str) or not server["url"]:
            raise ContractError(f"{at}/servers: missing URL")
    # Deliberately discard all imported origins.


def _content(compiler, body, at):
    content = mapping(body.get("content"), at + "/content")
    if set(content) != {"application/json"}:
        raise ContractError(f"{at}/content: expected application/json only")
    media = content["application/json"]
    at += "/content/application~1json"
    fields(media, at, {"schema", "example"})
    return compiler.compile(media.get("schema"), at + "/schema")[0]


def _operation(compiler, method, path, value, at):
    fields(value, at, {
        "summary", "description", "operationId", "servers", "requestBody", "responses"
    })
    _servers(value, at)
    for key in ("summary", "operationId"):
        if key in value and not isinstance(value[key], str):
            raise ContractError(f"{at}/{key}: expected text")
    request, required = None, False
    if "requestBody" in value:
        if method != "POST":
            raise ContractError(f"{at}/requestBody: only POST bodies supported")
        body = value["requestBody"]
        fields(body, at + "/requestBody", {"description", "required", "content"})
        required = body.get("required", False)
        if not isinstance(required, bool):
            raise ContractError(f"{at}/requestBody/required: expected boolean")
        request = _content(compiler, body, at + "/requestBody")

    responses = []
    for code, response in mapping(value.get("responses"), at + "/responses").items():
        location = pointer(at + "/responses", code)
        if not re.fullmatch("[1-5][0-9]{2}", code):
            raise ContractError(f"{location}: expected exact HTTP status")
        fields(response, location, {"description", "content"})
        if "description" not in response:
            raise ContractError(f"{location}/description: required")
        schema = _content(compiler, response, location) if "content" in response else None
        responses.append((int(code), schema))
    if not responses:
        raise ContractError(f"{at}/responses: empty")
    return Operation(method, path, REGISTRY.get((method, path)), request, required,
                     tuple(sorted(responses)))


def parse_contract(raw: bytes, media_type: str) -> tuple[Operation, ...]:
    doc = decode(raw, media_type)
    fields(doc, "", {"openapi", "info", "paths", "components", "servers"})
    version = doc.get("openapi")
    if not isinstance(version, str) or not re.fullmatch(r"3\.0\.[0-9]+", version):
        raise ContractError("/openapi: expected 3.0.x")
    info = doc.get("info")
    fields(info, "/info", {"title", "version", "description"})
    if not all(isinstance(info.get(k), str) and info[k] for k in ("title", "version")):
        raise ContractError("/info: title and version required")
    _servers(doc, "")
    components = doc.get("components", {})
    fields(components, "/components", {"schemas"})
    compiler = Compiler(components.get("schemas", {}))
    operations = []
    ids = set()
    for path, item in mapping(doc.get("paths"), "/paths").items():
        at = pointer("/paths", path)
        if not re.fullmatch(r"/[A-Za-z0-9._~/-]*", path) or (
            "//" in path or any(part in (".", "..") for part in path.split("/"))
        ):
            raise ContractError(f"{at}: expected literal path")
        fields(item, at, {"get", "post", "servers", "description", "summary"})
        _servers(item, at)
        if "summary" in item and not isinstance(item["summary"], str):
            raise ContractError(f"{at}/summary: expected text")
        if not {"get", "post"}.intersection(item):
            raise ContractError(f"{at}: missing operation")
        for key in ("get", "post"):
            if key in item:
                value = item[key]
                operations.append(_operation(compiler, key.upper(), path, value, at + "/" + key))
                if "operationId" in value:
                    identifier = value["operationId"]
                    if identifier in ids:
                        raise ContractError(f"{at}/{key}/operationId: duplicate")
                    ids.add(identifier)
    if not operations:
        raise ContractError("/paths: missing operations")
    return tuple(sorted(operations, key=lambda op: (op.path, op.method)))
