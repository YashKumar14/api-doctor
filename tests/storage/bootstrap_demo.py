"""Disposable database only. No reusable login credential is retained."""

import asyncio
import secrets

from storage.bootstrap import provision
from storage.database import Database


async def test():
    db = Database()
    try:
        created = await asyncio.gather(
            *(provision(db, "synthetic", secrets.token_urlsafe(32)) for _ in range(2))
        )
        assert sorted(created) == [False, True]
        print("Concurrent bootstrap passed")
    finally:
        await db.close()


asyncio.run(test())
