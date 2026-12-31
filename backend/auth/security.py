import asyncio
import hashlib
import secrets
import time
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from settings import WINDOW_SECONDS, Settings, settings

ISSUER = "api-doctor"
AUDIENCE = "local-api"
COOKIE = "doctor_refresh"
COOKIE_PATH = "/api/v1/auth"


class Fault(Exception):
    def __init__(self, status: int, code: str):
        self.status = status
        self.code = code


def invalid() -> Fault:
    return Fault(401, "authentication_required")


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Login(Form):
    username: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$")
    password: SecretStr = Field(min_length=1, max_length=128)


class Password(Form):
    password: SecretStr = Field(min_length=15, max_length=128)


class Change(Password):
    current: SecretStr = Field(min_length=1, max_length=128)


@dataclass(frozen=True)
class Principal:
    user: UUID
    session: UUID


def digest(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def load_key() -> bytes:
    key = Path("/run/secrets/jwt").read_bytes()
    if len(key) != 32 or len(set(key)) < 20:
        raise RuntimeError("Generate a random 32-byte signing key")
    return key


class Security:
    def __init__(self, key: bytes, config: Settings = settings):
        self.config = config
        self.key = key
        self.hasher = PasswordHasher()
        self.dummy = self.hasher.hash(secrets.token_urlsafe(32))
        self.capacity = asyncio.Semaphore(2)
        self.attempts: deque[tuple[float, str]] = deque()

    def throttle(self, name: str) -> None:
        now = time.monotonic()
        while self.attempts and self.attempts[0][0] <= now - WINDOW_SECONDS:
            self.attempts.popleft()
        if (
            len(self.attempts) >= self.config.auth_per_instance
            or sum(account == name for _, account in self.attempts)
            >= self.config.auth_per_account
        ):
            raise Fault(429, "try_later")
        self.attempts.append((now, name))

    async def hash(self, password: SecretStr) -> str:
        async with self.capacity:
            return await asyncio.to_thread(
                self.hasher.hash, password.get_secret_value()
            )

    async def matches(self, encoded: str | None, password: SecretStr) -> bool:
        async with self.capacity:
            try:
                valid = await asyncio.to_thread(
                    self.hasher.verify,
                    encoded or self.dummy,
                    password.get_secret_value(),
                )
                return bool(encoded and valid)
            except (VerificationError, InvalidHashError):
                return False

    def issue(self, p: Principal, expires: datetime) -> str:
        now = datetime.now(UTC)
        return jwt.encode(
            {
                "sub": str(p.user),
                "sid": str(p.session),
                "iss": ISSUER,
                "aud": AUDIENCE,
                "iat": now,
                "exp": min(now + timedelta(seconds=self.config.access_seconds), expires),
                "jti": str(uuid4()),
                "kind": "access",
            },
            self.key,
            algorithm="HS256",
            headers={"typ": "at+jwt"},
        )

    def decode(self, bearer: str) -> Principal:
        if not bearer.startswith("Bearer ") or len(bearer) > 2048:
            raise invalid()
        token = bearer[7:]
        try:
            data = jwt.decode(
                token,
                self.key,
                algorithms=["HS256"],
                audience=AUDIENCE,
                issuer=ISSUER,
                options={
                    "require": [
                        "sub",
                        "sid",
                        "iss",
                        "aud",
                        "exp",
                        "iat",
                        "jti",
                        "kind",
                    ],
                    "strict_aud": True,
                },
            )
            if (
                jwt.get_unverified_header(token).get("typ") != "at+jwt"
                or data["kind"] != "access"
            ):
                raise invalid()
            if any(type(data[k]) is not int for k in ("iat", "exp")):
                raise invalid()
            if not 0 < data["exp"] - data["iat"] <= self.config.access_seconds:
                raise invalid()
            return Principal(UUID(data["sub"]), UUID(data["sid"]))
        except (
            jwt.InvalidTokenError,
            TypeError,
            ValueError,
            AttributeError,
            OverflowError,
        ):
            raise invalid() from None
