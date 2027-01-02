import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from correlation import request_id
from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from storage.database import Database
from storage.schema import audit, sessions, tokens, users

from .security import Change, Fault, Login, Principal, Security, digest, invalid


async def log(
    db: AsyncSession,
    action: str,
    actor: UUID | None,
    subject: UUID | None = None,
    outcome: str = "success",
) -> None:
    await db.execute(
        insert(audit).values(
            actor_user_id=actor,
            action=action,
            outcome=outcome,
            subject_id=subject,
            request_id=request_id(),
        )
    )


async def revoke(db: AsyncSession, user: UUID) -> None:
    await db.execute(
        update(sessions)
        .where(sessions.c.user_id == user, sessions.c.revoked_at.is_(None))
        .values(revoked_at=func.now())
    )


async def live(db: AsyncSession, p: Principal) -> str:
    name = await db.scalar(
        select(users.c.username)
        .join(sessions)
        .where(
            users.c.id == p.user,
            users.c.active,
            sessions.c.id == p.session,
            sessions.c.revoked_at.is_(None),
            sessions.c.absolute_expires_at > func.clock_timestamp(),
        )
        .with_for_update(read=True, of=(users, sessions))
    )
    if not isinstance(name, str):
        raise invalid()
    return name


@dataclass(frozen=True, repr=False)
class Pair:
    access: str
    refresh: str
    seconds: int
    access_seconds: int


class Accounts:
    def __init__(self, database: Database, security: Security):
        self.database = database
        self.security = security

    async def pair(self, db: AsyncSession, p: Principal, expires: datetime) -> Pair:
        raw = secrets.token_urlsafe(32)
        now = datetime.now(UTC)
        await db.execute(
            insert(tokens).values(
                session_id=p.session,
                token_digest=digest(raw),
                issued_at=now,
                expires_at=expires,
            )
        )
        remaining = max(1, int((expires - now).total_seconds()))
        return Pair(
            self.security.issue(p, expires),
            raw,
            remaining,
            min(remaining, self.security.config.access_seconds),
        )

    async def login(self, form: Login) -> Pair:
        name = form.username.lower()
        self.security.throttle(name)
        async with self.database.transaction() as db:
            encoded = await db.scalar(select(func.credential_for(name)))
        ok = await self.security.matches(encoded, form.password)
        async with self.database.transaction() as db:
            user = await db.scalar(
                select(users.c.id)
                .where(users.c.username == name, users.c.active)
                .with_for_update()
            )
            if (
                user
                and ok
                and encoded == await db.scalar(select(func.credential_for(name)))
            ):
                p = Principal(user, uuid4())
                expires = datetime.now(UTC) + timedelta(
                    seconds=self.security.config.session_seconds
                )
                await db.execute(
                    insert(sessions).values(
                        id=p.session, user_id=user, absolute_expires_at=expires
                    )
                )
                await log(db, "login", user)
                return await self.pair(db, p, expires)
            await log(db, "login", None, outcome="denied")
        raise invalid()

    async def rotate(self, raw: str, logout: bool = False) -> Pair | None:
        if len(raw) != 43:
            raise invalid()
        async with self.database.transaction() as db:
            # Serialize on the family, then reread consumption under READ COMMITTED.
            key = digest(raw)
            sid = await db.scalar(
                select(tokens.c.session_id).where(tokens.c.token_digest == key)
            )
            row = (
                await db.execute(
                    select(sessions)
                    .join(users)
                    .where(
                        sessions.c.id == sid,
                        users.c.active,
                        sessions.c.revoked_at.is_(None),
                        sessions.c.absolute_expires_at > func.clock_timestamp(),
                    )
                    .with_for_update(of=sessions)
                )
            ).one_or_none()
            if not row:
                raise invalid()
            token = (
                await db.execute(
                    select(tokens).where(
                        tokens.c.token_digest == key, tokens.c.session_id == sid
                    )
                )
            ).one()
            if logout or token.consumed_at or token.expires_at <= datetime.now(UTC):
                await db.execute(
                    update(sessions)
                    .where(sessions.c.id == sid)
                    .values(revoked_at=func.now())
                )
                await log(
                    db,
                    "logout" if logout else "replay",
                    row.user_id,
                    outcome="success" if logout else "denied",
                )
                if logout:
                    return None
            else:
                await db.execute(
                    update(tokens)
                    .where(tokens.c.id == token.id)
                    .values(consumed_at=func.clock_timestamp())
                )
                return await self.pair(
                    db, Principal(row.user_id, row.id), row.absolute_expires_at
                )
        # Throw only after the revocation commits.
        raise invalid()

    async def logout(self, p: Principal) -> None:
        async with self.database.transaction() as db:
            await live(db, p)
            await db.execute(
                update(sessions)
                .where(sessions.c.id == p.session)
                .values(revoked_at=func.now())
            )
            await log(db, "logout", p.user)

    async def change(self, p: Principal, form: Change) -> None:
        async with self.database.transaction() as db:
            name = await live(db, p)
            encoded = await db.scalar(select(func.credential_for(name)))
        self.security.throttle(name)
        if not await self.security.matches(encoded, form.current):
            raise Fault(403, "incorrect_password")
        new = await self.security.hash(form.password)
        async with self.database.transaction() as db:
            await db.scalar(
                select(users.c.id).where(users.c.id == p.user).with_for_update()
            )
            await live(db, p)
            if encoded != await db.scalar(select(func.credential_for(name))):
                raise invalid()
            await db.execute(
                update(users)
                .where(users.c.id == p.user)
                .values(password_hash=new, updated_at=func.now())
            )
            await revoke(db, p.user)
            await log(db, "password.change", p.user)
