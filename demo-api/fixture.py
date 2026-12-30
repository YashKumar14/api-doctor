import httpx
from fastapi import FastAPI
from protocol import LIMIT, Item, Reply

fixture = FastAPI(openapi_url=None)


@fixture.get("/items/1")
async def item():
    return {"id": 1, "quantity": 2}


async def bounded(scope, receive, send):
    total = 0

    async def capture(event):
        nonlocal total
        for key, value in event.get("headers", []):
            if key.lower() == b"content-encoding" and value.lower() != b"identity":
                raise ValueError("encoding")
        total += len(event.get("body", b""))
        if total > LIMIT:
            raise ValueError("oversize")
        await send(event)

    await fixture(scope, receive, capture)


async def execute():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=bounded),
        trust_env=False,
        follow_redirects=False,
    ) as client:
        response = await client.get(
            "http://fixture.invalid/items/1", headers={"Accept-Encoding": "identity"}
        )
        return Reply(
            status=response.status_code, body=Item.model_validate_json(response.content)
        )
