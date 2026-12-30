import asyncio
import secrets

from argon2 import PasswordHasher
from storage.database import Database
from storage.schema import users


async def main():
    database = Database()
    digest = PasswordHasher().hash(secrets.token_urlsafe(32))
    try:
        async with database.transaction() as db:
            await db.execute(
                users.insert().values(username="member", password_hash=digest)
            )
    finally:
        await database.close()


asyncio.run(main())
