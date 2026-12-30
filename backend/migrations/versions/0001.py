"""Frozen PostgreSQL baseline. No imports of mutable application schema."""

from pathlib import Path
from uuid import UUID

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
TABLES = [
    "users",
    "roles",
    "permissions",
    "user_roles",
    "role_permissions",
    "projects",
    "project_members",
    "specifications",
    "operations",
    "test_cases",
    "revisions",
    "runs",
    "assertion_results",
    "analyses",
    "auth_sessions",
    "refresh_tokens",
    "audit_logs",
]
RESERVED = [
    "users.manage",
    "roles.manage",
    "permissions.manage",
    "projects.manage",
    "members.manage",
    "audit.read",
]
PROJECT = [
    "project.read",
    "results.read",
    "comparison.read",
    "results.export",
    "case.write",
    "suggestions.create",
    "run.execute",
    "diagnosis.create",
    "spec.import",
]


def seed():
    op.execute(
        "INSERT INTO projects(id,slug,name) VALUES ('00000000-0000-4000-8000-000000000002','local','Local demo')"
    )
    for i, code in enumerate(RESERVED + PROJECT, 100):
        scope = "system" if code in RESERVED else "project"
        op.execute(
            sa.text(
                "INSERT INTO permissions(id,code,scope,description) VALUES (:id,:code,:scope,:code)"
            ).bindparams(id=UUID(int=i), code=code, scope=scope)
        )
    for i, (role, codes) in enumerate(
        (
            ("admin", RESERVED),
            ("developer", PROJECT),
            ("tester", PROJECT[:-1]),
            ("viewer", PROJECT[:4]),
        ),
        10,
    ):
        scope = "system" if role == "admin" else "project"
        op.execute(
            sa.text(
                "INSERT INTO roles(id,code,scope,label) VALUES (:id,:role,:scope,:label)"
            ).bindparams(id=UUID(int=i), role=role, scope=scope, label=role.title())
        )
        for code in codes:
            op.execute(
                sa.text(
                    "INSERT INTO role_permissions SELECT r.id,p.id,r.scope FROM roles r,permissions p WHERE r.code=:role AND p.code=:code"
                ).bindparams(role=role, code=code)
            )


def upgrade():
    for statement in Path(__file__).with_name("baseline.sql").read_text().split(";"):
        if statement.strip():
            op.execute(statement.strip())
    seed()
    op.execute("""CREATE FUNCTION reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN RAISE EXCEPTION 'immutable history'; END; $$""")
    for name in TABLES[7:14] + ["audit_logs"]:
        op.execute(
            f"CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON {name} FOR EACH ROW EXECUTE FUNCTION reject_mutation()"
        )
    op.execute(
        "GRANT SELECT ON alembic_version,projects,roles,permissions,user_roles,role_permissions,specifications,operations,test_cases,revisions TO doctor_app,doctor_boot"
    )
    op.execute(
        "GRANT SELECT(id,username,active,created_at,updated_at,display_name) ON users TO doctor_app,doctor_boot"
    )
    op.execute(
        "GRANT INSERT ON users,user_roles,specifications,operations,test_cases,revisions,audit_logs TO doctor_boot"
    )
    op.execute(
        "GRANT SELECT ON runs,assertion_results,analyses,project_members TO doctor_app"
    )
    op.execute(
        "GRANT INSERT ON specifications,operations,test_cases,revisions,runs,assertion_results,analyses,audit_logs TO doctor_app"
    )
    op.execute("GRANT UPDATE(id) ON test_cases TO doctor_app")
    op.execute(
        "GRANT INSERT,UPDATE(name,archived_at,updated_at) ON projects TO doctor_app"
    )
    op.execute("GRANT INSERT,DELETE,UPDATE(role_id) ON project_members TO doctor_app")
    op.execute("GRANT INSERT ON roles,role_permissions TO doctor_app")
    op.execute("GRANT DELETE ON role_permissions TO doctor_app")
    op.execute("""CREATE TRIGGER reserved_grants BEFORE DELETE ON role_permissions
        FOR EACH ROW WHEN (OLD.scope='system') EXECUTE FUNCTION reject_mutation()""")
    op.execute("GRANT SELECT,INSERT,UPDATE(revoked_at) ON auth_sessions TO doctor_app")
    op.execute(
        "GRANT INSERT,SELECT,UPDATE(consumed_at) ON refresh_tokens TO doctor_app"
    )


def downgrade():
    op.execute("REVOKE SELECT ON alembic_version FROM doctor_app,doctor_boot")
    for table in reversed(TABLES):
        op.drop_table(table)
    op.execute("DROP FUNCTION reject_mutation()")
