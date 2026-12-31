"""SQLAlchemy Core schema. Explicit join keys, no implicit lazy loads."""

from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData(
    naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    }
)
unique = sa.UniqueConstraint
check = sa.CheckConstraint
stamp = sa.DateTime(timezone=True)
now = sa.func.now()


def col(
    name: str,
    kind: type[sa.types.TypeEngine[Any]] | sa.types.TypeEngine[Any] = sa.Text,
    **options: Any,
) -> sa.Column[Any]:
    return sa.Column(name, kind, nullable=options.pop("nullable", False), **options)


def ref(name: str, parent: str, nullable: bool = False) -> sa.Column[UUID]:
    return sa.Column(
        name,
        sa.Uuid,
        sa.ForeignKey(parent + ".id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=nullable,
    )


def entity(name: str, *fields: sa.schema.SchemaItem) -> sa.Table:
    return sa.Table(
        name,
        metadata,
        col("id", sa.Uuid, primary_key=True, default=uuid4),
        col("created_at", stamp, server_default=now),
        *fields,
    )


def scope_key(name: str, parent: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [name, "scope"],
        [parent + ".id", parent + ".scope"],
        ondelete="RESTRICT",
        onupdate="RESTRICT",
    )


def updated() -> sa.Column[Any]:
    return col("updated_at", stamp, server_default=now)


def actor() -> sa.Column[UUID]:
    return ref("actor_user_id", "users")


def container(name: str, kind: str = "object") -> sa.CheckConstraint:
    return check(f"jsonb_typeof({name})='{kind}'", name=name + "_shape")


users = entity(
    "users",
    col("username", unique=True),
    col("password_hash"),
    col("active", sa.Boolean, server_default=sa.true()),
    updated(),
    col("display_name", nullable=True),
    check("username COLLATE \"C\" ~ '^[a-z0-9][a-z0-9_.-]{0,63}$'", name="username"),
    check(
        "password_hash LIKE '$argon2id$%' AND length(password_hash)<=512", name="hash"
    ),
    check("length(btrim(display_name)) BETWEEN 1 AND 100", name="display"),
)
roles = entity(
    "roles",
    col("code", unique=True),
    col("scope"),
    col("label"),
    unique("id", "scope"),
    check(
        "code ~ '^[a-z][a-z0-9_]{0,47}$' AND length(btrim(label)) BETWEEN 1 AND 80",
        name="code",
    ),
    check(
        "(code='admin' AND scope='system') OR (code<>'admin' AND scope='project')",
        name="scope",
    ),
)
SYSTEM = (
    "users.manage",
    "roles.manage",
    "permissions.manage",
    "projects.manage",
    "members.manage",
    "audit.read",
)
READ = ("project.read", "results.read", "comparison.read", "results.export")
WRITE = ("case.write", "suggestions.create", "run.execute", "diagnosis.create")
PROJECT = (*READ, *WRITE, "spec.import")
permissions = entity(
    "permissions",
    col("code", unique=True),
    col("scope"),
    col("description"),
    unique("id", "scope"),
    check(
        f"(scope='system' AND code IN {SYSTEM}) OR (scope='project' AND code IN {PROJECT})",
        name="policy",
    ),
)
user_roles = sa.Table(
    "user_roles",
    metadata,
    ref("user_id", "users"),
    col("role_id", sa.Uuid),
    col("scope"),
    sa.PrimaryKeyConstraint("user_id", "role_id"),
    scope_key("role_id", "roles"),
    check("scope='system'", name="system"),
)
role_permissions = sa.Table(
    "role_permissions",
    metadata,
    col("role_id", sa.Uuid),
    col("permission_id", sa.Uuid),
    col("scope"),
    sa.PrimaryKeyConstraint("role_id", "permission_id"),
    scope_key("role_id", "roles"),
    scope_key("permission_id", "permissions"),
)
projects = entity(
    "projects",
    col("slug", unique=True),
    col("name"),
    updated(),
    col("archived_at", stamp, nullable=True),
    check(
        "length(slug)<=64 AND slug COLLATE \"C\" ~ '^[a-z0-9]+(-[a-z0-9]+)*$'",
        name="slug",
    ),
    check("length(btrim(name)) BETWEEN 1 AND 100", name="name"),
)
members = sa.Table(
    "project_members",
    metadata,
    ref("project_id", "projects"),
    ref("user_id", "users"),
    col("role_id", sa.Uuid),
    col("scope"),
    sa.PrimaryKeyConstraint("project_id", "user_id"),
    scope_key("role_id", "roles"),
    check("scope='project'", name="project"),
)
specs = entity(
    "specifications",
    ref("project_id", "projects"),
    actor(),
    col("format_version", sa.SmallInteger),
    check("format_version=1", name="version"),
)
operations = entity(
    "operations",
    ref("specification_id", "specifications"),
    col("method"),
    col("path"),
    col("contract", JSONB),
    unique("specification_id", "method", "path"),
    container("contract"),
    check(
        "method IN ('GET','POST') AND left(path,1)='/' AND length(path)<=512",
        name="route",
    ),
)
cases = entity("test_cases", ref("operation_id", "operations"))
revisions = entity(
    "revisions",
    ref("case_id", "test_cases"),
    actor(),
    col("revision_number", sa.Integer),
    col("input", JSONB),
    col("checks", JSONB),
    unique("case_id", "revision_number"),
    check("revision_number>=1", name="positive"),
    container("input"),
    container("checks", "array"),
)
runs = entity(
    "runs",
    ref("revision_id", "revisions"),
    actor(),
    col("variant"),
    col("elapsed_us", sa.BigInteger),
    col("status", sa.SmallInteger, nullable=True),
    col("safe_body", JSONB, nullable=True),
    col("verdict"),
    col("error_code", nullable=True),
    check(
        "elapsed_us>=0 AND variant IN ('normal','missingField')", name="variant_time"
    ),
    check(
        """(verdict IN ('pass','fail','unchecked') AND status IS NOT NULL AND status BETWEEN 100 AND 599 AND error_code IS NULL)
    OR (verdict='error' AND status IS NULL AND safe_body IS NULL AND error_code IS NOT NULL AND error_code IN ('timeout','transport','response_limit','encoding'))""",
        name="outcome",
    ),
)
results = entity(
    "assertion_results",
    ref("run_id", "runs"),
    col("check_index", sa.Integer),
    col("passed", sa.Boolean),
    col("expected", JSONB),
    col("actual", JSONB),
    col("reason", nullable=True),
    unique("run_id", "check_index"),
    check(
        "check_index>=0 AND reason IN ('missing','mismatch','invalid_json','missing_schema','withheld')",
        name="result",
    ),
    check(
        "reason NOT IN ('missing','withheld') OR actual='null'::jsonb", name="hidden"
    ),
)
analyses = entity(
    "analyses",
    ref("run_id", "runs"),
    actor(),
    unique("run_id"),
    col("source"),
    col("contract_excerpt", JSONB),
    col("hypotheses", JSONB),
    col("next_steps", JSONB),
    check("source IN ('mock','fallback','live')", name="source"),
    container("contract_excerpt"),
    container("hypotheses", "array"),
    container("next_steps", "array"),
)
sessions = entity(
    "auth_sessions",
    ref("user_id", "users"),
    col("absolute_expires_at", stamp),
    col("revoked_at", stamp, nullable=True),
    check("absolute_expires_at>created_at AND revoked_at>=created_at", name="time"),
)
tokens = entity(
    "refresh_tokens",
    ref("session_id", "auth_sessions"),
    col("token_digest", sa.LargeBinary, unique=True),
    col("issued_at", stamp),
    col("expires_at", stamp),
    col("consumed_at", stamp, nullable=True),
    check("octet_length(token_digest)=32", name="digest"),
    check("expires_at>issued_at AND consumed_at>=issued_at", name="time"),
)
ACTIONS = (
    *SYSTEM,
    *PROJECT,
    "bootstrap",
    "login",
    "logout",
    "replay",
    "password.change",
    "project.archive",
    "project.restore",
)
audit = entity(
    "audit_logs",
    ref("actor_user_id", "users", True),
    ref("project_id", "projects", True),
    col("action"),
    col("outcome"),
    col("request_id", sa.Uuid),
    col("subject_id", sa.Uuid, nullable=True),
    check(
        f"action IN {ACTIONS} AND outcome IN ('success','denied','failure')",
        name="event",
    ),
)

for table, key in (
    (specs, "project_id"),
    (cases, "operation_id"),
    (runs, "revision_id"),
    (audit, "project_id"),
):
    sa.Index(
        "ix_" + table.name + "_history",
        table.c[key],
        table.c.created_at.desc(),
        table.c.id.desc(),
    )
for table, key in (
    (members, "user_id"),
    (members, "role_id"),
    (user_roles, "role_id"),
    (role_permissions, "permission_id"),
    (sessions, "user_id"),
    (sessions, "absolute_expires_at"),
    (tokens, "session_id"),
    (tokens, "expires_at"),
):
    sa.Index(None, table.c[key])

sa.Index("ix_audit_retention", audit.c.created_at, audit.c.id)
