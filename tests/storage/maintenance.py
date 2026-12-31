"""Disposable owner-side smoke check. Roll back all synthetic records."""

import asyncio
from uuid import uuid4

from sqlalchemy import text
from storage.database import Database
from storage.maintenance import cleanup


async def verify() -> None:
    database = Database()
    try:
        async with database.sessions() as db:
            user = await db.scalar(text("SELECT id FROM users LIMIT 1"))
            for age in (0, 8):
                params = {"user": user, "sid": uuid4(), "age": age}
                await db.execute(
                    text("""INSERT INTO auth_sessions
                        (id, user_id, created_at, absolute_expires_at)
                        VALUES (:sid, :user, now() - make_interval(days => :age),
                        now() + make_interval(days => 7 - :age))"""),
                    params,
                )
                await db.execute(
                    text("""INSERT INTO refresh_tokens
                        (id, session_id, token_digest, issued_at, consumed_at, expires_at)
                        SELECT :id, id, :digest, created_at, created_at, absolute_expires_at
                        FROM auth_sessions WHERE id = :sid"""),
                    {"id": uuid4(), "sid": params["sid"], "digest": bytes([age]) * 32},
                )
                await db.execute(
                    text("""INSERT INTO audit_logs
                        (id, created_at, action, outcome, request_id)
                        VALUES (:id, now() - make_interval(days => :age),
                                'login', 'success', :request)"""),
                    {"id": uuid4(), "age": age, "request": uuid4()},
                )
            assert await cleanup(db, None) == (1, 1, 0)
            assert await cleanup(db, 7) == (0, 0, 1)
            assert await cleanup(db, 7) == (0, 0, 0)
            assert await db.scalar(text("SELECT count(*) FROM refresh_tokens")) == 1
            assert await db.scalar(text("SELECT count(*) FROM auth_sessions")) == 1
            await db.rollback()
    finally:
        await database.close()


asyncio.run(verify())
