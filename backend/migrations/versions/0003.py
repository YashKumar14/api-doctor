"""Permit bounded owner retention while preserving the API's append-only grants."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_index("ix_audit_retention", "audit_logs", ["created_at", "id"])
    op.execute("DROP TRIGGER immutable ON audit_logs")
    op.execute("""CREATE FUNCTION public.guard_audit_retention() RETURNS trigger
        LANGUAGE plpgsql SET search_path=pg_catalog AS $$
        DECLARE days integer;
        BEGIN
          IF TG_OP = 'DELETE' AND current_user = 'doctor_owner' THEN
            days := nullif(current_setting('doctor.retention_days', true), '')::integer;
            IF days BETWEEN 1 AND 3650
               AND OLD.created_at < CURRENT_TIMESTAMP - make_interval(days => days)
            THEN RETURN OLD; END IF;
          END IF;
          RAISE EXCEPTION 'immutable audit record' USING ERRCODE='23514';
        END; $$""")
    op.execute("""CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION public.guard_audit_retention()""")


def downgrade() -> None:
    op.execute("DROP TRIGGER immutable ON audit_logs")
    op.execute("DROP FUNCTION public.guard_audit_retention()")
    op.execute("""CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION reject_mutation()""")
    op.drop_index("ix_audit_retention", table_name="audit_logs")
