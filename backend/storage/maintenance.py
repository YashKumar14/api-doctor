"""One bounded maintenance transaction per explicit owner invocation."""

import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .database import Database


def retention_days(value: str | None) -> int | None:
    if value is None:
        return None
    if not (value.isascii() and value.isdecimal() and len(value) <= 4):
        raise ValueError("Invalid audit retention")
    days = int(value)
    if not 1 <= days <= 3650:
        raise ValueError("Audit retention must be 1 to 3650 days")
    return days


async def cleanup(db: AsyncSession, days: int | None) -> tuple[int, int, int]:
    if await db.scalar(text("SELECT current_user")) != "doctor_owner":
        raise PermissionError("Maintenance requires the migration owner")
    # Never remove consumed digests from a live family. Lock parents before
    # children in the same order as rotation. Large families span batches.
    parents = await db.scalars(
            text("""SELECT id FROM auth_sessions
                WHERE absolute_expires_at <= CURRENT_TIMESTAMP
                ORDER BY absolute_expires_at, id LIMIT 100 FOR UPDATE SKIP LOCKED""")
    )
    expired = list(parents)
    removed = closed = purged = 0
    if expired:
        ids = {"ids": expired}
        rows = await db.scalars(
            text("""DELETE FROM refresh_tokens WHERE id IN (
                    SELECT id FROM refresh_tokens WHERE session_id = ANY(:ids)
                    LIMIT 1000) RETURNING id"""),
            ids,
        )
        removed = len(rows.all())
        rows = await db.scalars(
            text("""DELETE FROM auth_sessions s WHERE id = ANY(:ids)
                    AND NOT EXISTS (SELECT FROM refresh_tokens WHERE session_id = s.id)
                    RETURNING id"""),
            ids,
        )
        closed = len(rows.all())
    if days is not None:
        if not 1 <= days <= 3650:
            raise ValueError("Invalid audit retention")
        await db.execute(
            text("SELECT set_config('doctor.retention_days', :value, true)"),
            {"value": str(days)},
        )
        rows = await db.scalars(
            text("""DELETE FROM audit_logs WHERE id IN (
                    SELECT id FROM audit_logs
                    WHERE created_at < CURRENT_TIMESTAMP - make_interval(days => :days)
                    ORDER BY created_at, id LIMIT 1000 FOR UPDATE SKIP LOCKED)
                    RETURNING id"""),
            {"days": days},
        )
        purged = len(rows.all())
    return removed, closed, purged


async def main() -> None:
    days = retention_days(os.getenv("DOCTOR_AUDIT_RETENTION_DAYS"))
    database = Database()
    try:
        async with database.transaction() as db:
            counts = await cleanup(db, days)
        print("Removed tokens, sessions, audit events:", *counts)
    finally:
        await database.close()


if __name__ == "__main__":
    asyncio.run(main())
