"""Peer-only connections. UIDs are assigned by Compose, never by HTTP callers."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from settings import Settings, settings
from sqlalchemy import URL, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .access import Conflict

IDENTITIES = {10001: "doctor_app", 10002: "doctor_owner", 10003: "doctor_boot"}


def url() -> URL:
    if any(
        os.getenv(k)
        for k in ("PGHOSTADDR", "PGSERVICE", "PGSERVICEFILE", "PGPASSWORD", "PGOPTIONS")
    ):
        raise StorageFailure("Unexpected libpq override")
    return URL.create(
        "postgresql+psycopg",
        username=IDENTITIES[os.getuid()],
        database="doctor",
        query={"host": "/var/run/postgresql", "port": "5432"},
    )


class StorageFailure(Exception):
    """No SQL, identity or input diagnostics cross the persistence boundary."""


class Database:
    def __init__(self, config: Settings = settings) -> None:
        self.engine = create_async_engine(
            url(),
            hide_parameters=True,
            pool_size=config.db_pool_size,
            max_overflow=0,
            pool_timeout=config.db_pool_wait_seconds,
            connect_args={
                "connect_timeout": config.db_connect_seconds,
                "options": (
                    f"-c timezone=UTC -c statement_timeout={config.db_statement_ms} "
                    f"-c lock_timeout={config.db_lock_ms}"
                ),
            },
        )
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncSession]:
        try:
            async with self.sessions.begin() as session:
                version = await session.scalar(
                    text("SELECT version_num FROM alembic_version")
                )
                if version != "0003":
                    raise StorageFailure("Unexpected migration head")
                yield session
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) == "23505":
                raise Conflict from None
            raise StorageFailure("Storage constraint rejected") from None
        except SQLAlchemyError:
            raise StorageFailure("Storage unavailable or write rejected") from None

    async def close(self) -> None:
        await self.engine.dispose()
