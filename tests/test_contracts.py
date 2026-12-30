import json
import socket

import pytest
import yaml

from contracts import ContractError, parse_contract

JSON = "application/json"
YAML = "application/yaml"


def ref(name):
    return {"$ref": "#/components/schemas/" + name}


def content(schema):
    return {"application/json": {"schema": schema}}


def fixture():
    return {
        "openapi": "3.0.3",
        "info": {"title": "Synthetic", "version": "1"},
        "servers": [{"url": "https://discard.invalid"}],
        "components": {"schemas": {
            "Item": {
                "type": "object",
                "required": ["quantity"],
                "properties": {
                    "quantity": {"type": "integer", "minimum": 1, "maximum": 5},
                    "tags": {"type": "array", "items": {"type": "string", "enum": ["a", "b"]}},
                    "valid": {"type": "boolean"},
                    "cost": {"type": "number"},
                },
                "example": {"quantity": "SECRET_MARKER"},
            }
        }},
        "paths": {
            "/items/1": {"get": {"responses": {
                "200": {"description": "ok", "content": content(ref("Item"))}
            }}},
            "/items": {"post": {
                "requestBody": {"required": True, "content": content(ref("Item"))},
                "responses": {"200": {"description": "ok"}, "400": {"description": "invalid"}},
            }},
        },
    }


def parse(doc):
    return parse_contract(json.dumps(doc).encode(), JSON)


def test_equivalent_and_offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("network access")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    doc = fixture()
    operations = parse(doc)
    assert operations == parse_contract(yaml.safe_dump(doc, sort_keys=False).encode(), YAML)
    post, get = operations
    assert (get.method, get.path, get.fixture) == ("GET", "/items/1", "item1")
    assert post.fixture is None and post.body_required
    assert post.request == dict(get.responses)[200]
    assert post.request.required == {"quantity"}
    props = dict(post.request.properties)
    assert (props["quantity"].minimum, props["quantity"].maximum) == (1, 5)
    assert props["tags"].items.enum == ("a", "b")
    assert "SECRET_MARKER" not in repr(operations)
    assert "discard.invalid" not in repr(operations)
    doc["components"]["schemas"]["Unused"] = {"$ref": "https://discard.invalid/schema"}
    with pytest.raises(ContractError):
        parse(doc)


def test_exact_registry_and_atomic_rejection():
    doc = fixture()
    paths = doc["paths"]
    paths["/items/1"]["post"] = paths.pop("/items")["post"]
    paths["/items/10"] = {"get": paths["/items/1"]["get"]}
    assert [op.fixture for op in parse(doc)] == ["item1", None, None]
    paths["/last"] = {"delete": {}}
    with pytest.raises(ContractError, match="/paths/~1last/delete"):
        parse(doc)


@pytest.mark.parametrize("extra", [
    b'x: 1\nx-x: 2', b'x: &a [*a]', b'x: *unknown', b'x: !!str 1',
    b'x: !custom value', b'x: .inf', b'x: 1\n---\nb: 2', b'x: [',
    b'x: &a 1\nx-copy: *a', b'x: {<<: {a: 1}}',
])
def test_unsafe_yaml(extra):
    raw = yaml.safe_dump(fixture()).encode() + b"x-" + extra
    with pytest.raises(ContractError):
        parse_contract(raw, YAML)


@pytest.mark.parametrize("extra", [
    b'"x":1,"x":2', b'"x":NaN', b'"x":1e999', b'"x":"\xff"', b'"x":[',
])
def test_unsafe_json(extra):
    raw = json.dumps(fixture()).encode()[:-1] + b', "x-extra":{' + extra + b'}}'
    with pytest.raises(ContractError):
        parse_contract(raw, JSON)


def test_strict_media_type():
    raw = json.dumps(fixture()).encode()
    with pytest.raises(ContractError):
        parse_contract(raw, "text/plain")
    with pytest.raises(ContractError):
        parse_contract(yaml.safe_dump(fixture()).encode(), JSON)


@pytest.mark.parametrize("schema", [
    {"$ref": "file:///tmp/schema"},
    {"$ref": "#/paths/foo"},
    ref("Missing"),
    ref("Unused"),
    {**ref("Item"), "type": "integer"},
    {"type": "array"},
    {"type": "object", "required": ["missing"]},
    {"type": "integer", "minimum": True},
    {"type": "number", "minimum": 2, "maximum": 1},
    {"type": "integer", "enum": [True]},
    {"type": "string", "enum": ["a", "a"]},
    {"type": "string", "pattern": ".*"},
    {"type": "object", "allOf": []},
    {"type": []},
])
def test_unused_schemas_are_checked(schema):
    doc = fixture()
    doc["components"]["schemas"]["Unused"] = schema
    with pytest.raises(ContractError):
        parse(doc)


@pytest.mark.parametrize("change", [
    {"openapi": "3.1.0"}, {"info": {}}, {"paths": {}},
    {"paths": {"//host": {"get": {}}}}, {"servers": "bad"},
    {"paths": {"/x": {"get": {"responses": {}}}}},
    {"paths": {"/x": {"get": {"responses": {"default": {"description": "ok"}}}}}},
    {"paths": {"/x": {"post": {"responses": {"200": {"description": "ok",
        "content": {"text/plain": {}}}}}}}},
])
def test_bad_contract(change):
    with pytest.raises(ContractError):
        parse(fixture() | change)


@pytest.mark.parametrize("media", [JSON, YAML])
def test_byte_limit(media):
    raw = json.dumps(fixture()).encode().ljust(1 << 20)
    assert parse_contract(raw, media)
    with pytest.raises(ContractError, match="1 MiB"):
        parse_contract(raw + b" ", media)


@pytest.mark.parametrize("media", [JSON, YAML])
def test_container_depth(media):
    doc = fixture()
    nested = "leaf"
    for _ in range(31):
        nested = [nested]
    doc["x-depth"] = nested
    assert parse_contract(json.dumps(doc).encode(), media)
    doc["x-depth"] = [nested]
    with pytest.raises(ContractError, match="32"):
        parse_contract(json.dumps(doc).encode(), media)


def test_reference_chain_and_cycle():
    doc = fixture()
    definitions = doc["components"]["schemas"]
    definitions["0"] = {"type": "string"}
    for i in range(1, 32):
        definitions[str(i)] = ref(str(i - 1))
    assert parse(doc)
    definitions["32"] = ref("31")
    with pytest.raises(ContractError, match="depth"):
        parse(doc)
    definitions["0"] = ref("1")
    with pytest.raises(ContractError, match="recursive"):
        parse(doc)


def test_expansion_budget():
    doc = fixture()
    # Six nodes in Item counted at definition, request and response, plus one
    # Leaf definition and one Wide object. Each additional property costs one.
    definitions = doc["components"]["schemas"]
    definitions["Leaf"] = {"type": "integer"}
    props = {str(i): ref("Leaf") for i in range(9980)}
    definitions["Wide"] = {"type": "object", "properties": props}
    assert parse(doc)
    props["extra"] = ref("Leaf")
    with pytest.raises(ContractError, match="10000"):
        parse(doc)


def test_exponential_expansion():
    doc = fixture()
    definitions = doc["components"]["schemas"]
    for i in range(20):
        previous = "Item" if not i else str(i - 1)
        definitions[str(i)] = {
            "type": "object", "properties": {"a": ref(previous), "b": ref(previous)}
        }
    with pytest.raises(ContractError, match="10000"):
        parse(doc)
