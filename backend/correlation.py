"""Share only a server-generated identifier across request-local audit writes."""

from contextvars import ContextVar
from uuid import UUID, uuid4

current_id: ContextVar[UUID | None] = ContextVar("current_id", default=None)


def request_id() -> UUID:
    # Maintenance and bootstrap operations may run outside HTTP.
    return current_id.get() or uuid4()
