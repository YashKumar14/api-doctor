import asyncio
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

LIMIT = 1 << 20


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Job(Message):
    action: Literal["probe", "item1"]
    boot: UUID | None = None


class Ready(Message):
    boot: UUID
    isolated: Literal[True]


class Item(Message):
    id: Literal[1]
    quantity: Literal[2]


class Reply(Message):
    status: Literal[200]
    body: Item


async def read(reader, schema):
    size = int.from_bytes(await reader.readexactly(4), "big")
    if not 0 < size <= LIMIT:
        raise ValueError("invalid frame")
    return schema.model_validate_json(await reader.readexactly(size))


async def write(writer, message):
    data = message.model_dump_json().encode()
    if len(data) > LIMIT:
        raise ValueError("oversize")
    writer.write(len(data).to_bytes(4, "big") + data)
    await writer.drain()


async def exchange(path, action, boot=None):
    reader, writer = await asyncio.open_unix_connection(path)
    try:
        await write(writer, Job(action=action, boot=boot))
        return await read(reader, Ready if action == "probe" else Reply)
    finally:
        writer.close()
        await writer.wait_closed()
