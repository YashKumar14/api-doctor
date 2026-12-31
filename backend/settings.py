"""Process-local, nonsecret limits. Only explicit Compose inputs are supported."""

import os
import re
from collections.abc import Mapping
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

WINDOW_SECONDS = 60


class Settings(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", strict=True, validate_default=True,
        hide_input_in_errors=True,
    )

    access_seconds: int = Field(default=900, ge=60, le=900)
    session_seconds: int = Field(default=604800, ge=3600, le=604800)
    auth_per_account: int = Field(default=6, ge=1, le=6)
    auth_per_instance: int = Field(default=30, ge=1, le=30)
    runs_per_minute: int = Field(default=30, ge=1, le=30)
    execution_seconds: int = Field(default=5, ge=1, le=5)
    probe_ms: int = Field(default=1000, ge=100, le=1000)
    db_pool_size: int = Field(default=4, ge=1, le=4)
    db_pool_wait_seconds: int = Field(default=5, ge=1, le=5)
    db_connect_seconds: int = Field(default=5, ge=2, le=5)
    db_statement_ms: int = Field(default=5000, ge=1000, le=5000)
    db_lock_ms: int = Field(default=3000, ge=250, le=3000)

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.auth_per_account > self.auth_per_instance:
            raise ValueError("Account rate exceeds instance rate")
        if self.db_lock_ms >= self.db_statement_ms:
            raise ValueError("Database lock timeout must precede statement timeout")
        return self

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        values: dict[str, int] = {}
        for field in cls.model_fields:
            name = "DOCTOR_" + field.upper()
            raw = env.get(name)
            if raw is not None:
                if not re.fullmatch(r"[1-9][0-9]{0,5}", raw):
                    raise ValueError(f"Expected a positive decimal integer for {name}")
                values[field] = int(raw)
        try:
            return cls.model_validate(values)
        except ValidationError as exc:
            issue = exc.errors(include_input=False, include_url=False)[0]
            if issue["loc"]:
                key = str(issue["loc"][0]).upper()
                raise ValueError(f"Out of range: DOCTOR_{key}") from None
            raise ValueError(issue["msg"]) from None


def retention_days(value: str | None) -> int | None:
    """Only the explicit owner maintenance job may opt in to audit deletion."""
    if value is None:
        return None
    if not re.fullmatch(r"[1-9][0-9]{0,3}", value) or int(value) > 3650:
        raise ValueError("Audit retention must be 1 to 3650 days")
    return int(value)


settings = Settings.from_env(os.environ)
