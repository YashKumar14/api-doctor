"""Limited credential lookup, account management and last-admin guards."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""CREATE FUNCTION public.credential_for(login text) RETURNS text
        LANGUAGE sql SECURITY DEFINER STABLE SET search_path=pg_catalog AS $$
        SELECT password_hash FROM public.users WHERE username=login AND active
        $$""")
    op.execute("REVOKE ALL ON FUNCTION public.credential_for(text) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION public.credential_for(text) TO doctor_app")
    op.execute(
        "GRANT INSERT(id,username,password_hash,display_name),UPDATE(display_name,password_hash,active,updated_at) ON users TO doctor_app"
    )
    op.execute("GRANT INSERT,DELETE ON user_roles TO doctor_app")
    op.execute("GRANT UPDATE(label),DELETE ON roles TO doctor_app")
    op.execute("GRANT UPDATE(description) ON permissions TO doctor_app")
    op.execute("GRANT SELECT ON audit_logs TO doctor_app")
    op.execute("""CREATE TRIGGER protected_role BEFORE DELETE OR UPDATE ON roles
        FOR EACH ROW WHEN (OLD.scope='system')
        EXECUTE FUNCTION reject_mutation()""")
    op.execute("""CREATE TRIGGER default_role BEFORE DELETE ON roles
        FOR EACH ROW WHEN (OLD.code IN ('developer','tester','viewer'))
        EXECUTE FUNCTION reject_mutation()""")
    op.execute("""CREATE TRIGGER protected_permission BEFORE UPDATE ON permissions
        FOR EACH ROW WHEN (OLD.scope='system') EXECUTE FUNCTION reject_mutation()""")
    op.execute("""CREATE FUNCTION public.guard_active_admin() RETURNS trigger
        LANGUAGE plpgsql SET search_path=pg_catalog AS $$
        BEGIN
          PERFORM pg_advisory_xact_lock(37194721);
          IF NOT EXISTS (SELECT FROM public.user_roles a JOIN public.users u ON a.user_id=u.id WHERE u.active)
          THEN RAISE EXCEPTION 'active administrator required' USING ERRCODE='23514'; END IF;
          RETURN NULL;
        END; $$""")
    op.execute("""CREATE TRIGGER guard_disable AFTER UPDATE OF active ON users
        FOR EACH ROW WHEN (OLD.active AND NOT NEW.active) EXECUTE FUNCTION guard_active_admin()""")
    op.execute("""CREATE TRIGGER guard_revoke AFTER DELETE ON user_roles
        FOR EACH ROW EXECUTE FUNCTION guard_active_admin()""")


def downgrade() -> None:
    for table, name in (
        ("users", "guard_disable"),
        ("user_roles", "guard_revoke"),
        ("roles", "protected_role"),
        ("roles", "default_role"),
        ("permissions", "protected_permission"),
    ):
        op.execute(f"DROP TRIGGER {name} ON {table}")
    op.execute("DROP FUNCTION public.guard_active_admin()")
    op.execute("DROP FUNCTION public.credential_for(text)")
    op.execute(
        "REVOKE INSERT(id,username,password_hash,display_name),UPDATE(display_name,password_hash,active,updated_at) ON users FROM doctor_app"
    )
    op.execute("REVOKE INSERT,DELETE ON user_roles FROM doctor_app")
    op.execute("REVOKE UPDATE(label),DELETE ON roles FROM doctor_app")
    op.execute("REVOKE UPDATE(description) ON permissions FROM doctor_app")
    op.execute("REVOKE SELECT ON audit_logs FROM doctor_app")
