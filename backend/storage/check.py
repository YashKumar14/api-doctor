import asyncio

from isolation import restrict, verify
from sqlalchemy import text

from .bootstrap import seeded
from .database import Database, StorageFailure


async def main() -> None:
    database = Database()
    try:
        async with database.transaction() as db:
            if not await db.scalar(
                text("SELECT inet_server_addr() IS NULL AND current_user='doctor_app'")
            ):
                raise StorageFailure("Unexpected transport")
            if not await seeded(db):
                raise StorageFailure("Bootstrap required")
        print("Restricted app peer, Unix socket and seed verified")
    finally:
        await database.close()


if __name__ == "__main__":
    restrict()
    verify()
    asyncio.run(main())
