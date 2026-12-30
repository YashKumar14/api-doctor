CREATE TABLE users (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	username TEXT NOT NULL,
	password_hash TEXT NOT NULL,
	active BOOLEAN DEFAULT true NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	display_name TEXT,
	CONSTRAINT pk_users PRIMARY KEY (id),
	CONSTRAINT ck_users_username CHECK (username COLLATE "C" ~ '^[a-z0-9][a-z0-9_.-]{0,63}$'),
	CONSTRAINT ck_users_hash CHECK (password_hash LIKE '$argon2id$%' AND length(password_hash)<=512),
	CONSTRAINT ck_users_display CHECK (length(btrim(display_name)) BETWEEN 1 AND 100),
	CONSTRAINT uq_users_username UNIQUE (username)
);
CREATE TABLE roles (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	code TEXT NOT NULL,
	scope TEXT NOT NULL,
	label TEXT NOT NULL,
	CONSTRAINT pk_roles PRIMARY KEY (id),
	CONSTRAINT uq_roles_id_scope UNIQUE (id, scope),
	CONSTRAINT ck_roles_code CHECK (code ~ '^[a-z][a-z0-9_]{0,47}$' AND length(btrim(label)) BETWEEN 1 AND 80),
	CONSTRAINT ck_roles_scope CHECK ((code='admin' AND scope='system') OR (code<>'admin' AND scope='project')),
	CONSTRAINT uq_roles_code UNIQUE (code)
);
CREATE TABLE permissions (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	code TEXT NOT NULL,
	scope TEXT NOT NULL,
	description TEXT NOT NULL,
	CONSTRAINT pk_permissions PRIMARY KEY (id),
	CONSTRAINT uq_permissions_id_scope UNIQUE (id, scope),
	CONSTRAINT ck_permissions_policy CHECK ((scope='system' AND code IN ('users.manage', 'roles.manage', 'permissions.manage', 'projects.manage', 'members.manage', 'audit.read')) OR (scope='project' AND code IN ('project.read', 'results.read', 'comparison.read', 'results.export', 'case.write', 'suggestions.create', 'run.execute', 'diagnosis.create', 'spec.import'))),
	CONSTRAINT uq_permissions_code UNIQUE (code)
);
CREATE TABLE user_roles (
	user_id UUID NOT NULL,
	role_id UUID NOT NULL,
	scope TEXT NOT NULL,
	CONSTRAINT pk_user_roles PRIMARY KEY (user_id, role_id),
	CONSTRAINT fk_user_roles_role_id FOREIGN KEY(role_id, scope) REFERENCES roles (id, scope) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT ck_user_roles_system CHECK (scope='system'),
	CONSTRAINT fk_user_roles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_user_roles_role_id ON user_roles (role_id);
CREATE TABLE role_permissions (
	role_id UUID NOT NULL,
	permission_id UUID NOT NULL,
	scope TEXT NOT NULL,
	CONSTRAINT pk_role_permissions PRIMARY KEY (role_id, permission_id),
	CONSTRAINT fk_role_permissions_role_id FOREIGN KEY(role_id, scope) REFERENCES roles (id, scope) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_role_permissions_permission_id FOREIGN KEY(permission_id, scope) REFERENCES permissions (id, scope) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_role_permissions_permission_id ON role_permissions (permission_id);
CREATE TABLE projects (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	slug TEXT NOT NULL,
	name TEXT NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	archived_at TIMESTAMP WITH TIME ZONE,
	CONSTRAINT pk_projects PRIMARY KEY (id),
	CONSTRAINT ck_projects_slug CHECK (length(slug)<=64 AND slug COLLATE "C" ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
	CONSTRAINT ck_projects_name CHECK (length(btrim(name)) BETWEEN 1 AND 100),
	CONSTRAINT uq_projects_slug UNIQUE (slug)
);
CREATE TABLE project_members (
	project_id UUID NOT NULL,
	user_id UUID NOT NULL,
	role_id UUID NOT NULL,
	scope TEXT NOT NULL,
	CONSTRAINT pk_project_members PRIMARY KEY (project_id, user_id),
	CONSTRAINT fk_project_members_role_id FOREIGN KEY(role_id, scope) REFERENCES roles (id, scope) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT ck_project_members_project CHECK (scope='project'),
	CONSTRAINT fk_project_members_project_id FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_project_members_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_project_members_role_id ON project_members (role_id);
CREATE INDEX ix_project_members_user_id ON project_members (user_id);
CREATE TABLE specifications (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	project_id UUID NOT NULL,
	actor_user_id UUID NOT NULL,
	format_version SMALLINT NOT NULL,
	CONSTRAINT pk_specifications PRIMARY KEY (id),
	CONSTRAINT ck_specifications_version CHECK (format_version=1),
	CONSTRAINT fk_specifications_project_id FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_specifications_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_specifications_history ON specifications (project_id, created_at DESC, id DESC);
CREATE TABLE operations (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	specification_id UUID NOT NULL,
	method TEXT NOT NULL,
	path TEXT NOT NULL,
	contract JSONB NOT NULL,
	CONSTRAINT pk_operations PRIMARY KEY (id),
	CONSTRAINT uq_operations_specification_id_method_path UNIQUE (specification_id, method, path),
	CONSTRAINT ck_operations_contract_shape CHECK (jsonb_typeof(contract)='object'),
	CONSTRAINT ck_operations_route CHECK (method IN ('GET','POST') AND left(path,1)='/' AND length(path)<=512),
	CONSTRAINT fk_operations_specification_id FOREIGN KEY(specification_id) REFERENCES specifications (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE TABLE test_cases (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	operation_id UUID NOT NULL,
	CONSTRAINT pk_test_cases PRIMARY KEY (id),
	CONSTRAINT fk_test_cases_operation_id FOREIGN KEY(operation_id) REFERENCES operations (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_test_cases_history ON test_cases (operation_id, created_at DESC, id DESC);
CREATE TABLE revisions (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	case_id UUID NOT NULL,
	actor_user_id UUID NOT NULL,
	revision_number INTEGER NOT NULL,
	input JSONB NOT NULL,
	checks JSONB NOT NULL,
	CONSTRAINT pk_revisions PRIMARY KEY (id),
	CONSTRAINT uq_revisions_case_id_revision_number UNIQUE (case_id, revision_number),
	CONSTRAINT ck_revisions_positive CHECK (revision_number>=1),
	CONSTRAINT ck_revisions_input_shape CHECK (jsonb_typeof(input)='object'),
	CONSTRAINT ck_revisions_checks_shape CHECK (jsonb_typeof(checks)='array'),
	CONSTRAINT fk_revisions_case_id FOREIGN KEY(case_id) REFERENCES test_cases (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_revisions_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE TABLE runs (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	revision_id UUID NOT NULL,
	actor_user_id UUID NOT NULL,
	variant TEXT NOT NULL,
	elapsed_us BIGINT NOT NULL,
	status SMALLINT,
	safe_body JSONB,
	verdict TEXT NOT NULL,
	error_code TEXT,
	CONSTRAINT pk_runs PRIMARY KEY (id),
	CONSTRAINT ck_runs_variant_time CHECK (elapsed_us>=0 AND variant IN ('normal','missingField')),
	CONSTRAINT ck_runs_outcome CHECK ((verdict IN ('pass','fail','unchecked') AND status IS NOT NULL AND status BETWEEN 100 AND 599 AND error_code IS NULL)
    OR (verdict='error' AND status IS NULL AND safe_body IS NULL AND error_code IS NOT NULL AND error_code IN ('timeout','transport','response_limit','encoding'))),
	CONSTRAINT fk_runs_revision_id FOREIGN KEY(revision_id) REFERENCES revisions (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_runs_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_runs_history ON runs (revision_id, created_at DESC, id DESC);
CREATE TABLE assertion_results (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	run_id UUID NOT NULL,
	check_index INTEGER NOT NULL,
	passed BOOLEAN NOT NULL,
	expected JSONB NOT NULL,
	actual JSONB NOT NULL,
	reason TEXT,
	CONSTRAINT pk_assertion_results PRIMARY KEY (id),
	CONSTRAINT uq_assertion_results_run_id_check_index UNIQUE (run_id, check_index),
	CONSTRAINT ck_assertion_results_result CHECK (check_index>=0 AND reason IN ('missing','mismatch','invalid_json','missing_schema','withheld')),
	CONSTRAINT ck_assertion_results_hidden CHECK (reason NOT IN ('missing','withheld') OR actual='null'::jsonb),
	CONSTRAINT fk_assertion_results_run_id FOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE TABLE analyses (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	run_id UUID NOT NULL,
	actor_user_id UUID NOT NULL,
	source TEXT NOT NULL,
	contract_excerpt JSONB NOT NULL,
	hypotheses JSONB NOT NULL,
	next_steps JSONB NOT NULL,
	CONSTRAINT pk_analyses PRIMARY KEY (id),
	CONSTRAINT uq_analyses_run_id UNIQUE (run_id),
	CONSTRAINT ck_analyses_source CHECK (source IN ('mock','fallback','live')),
	CONSTRAINT ck_analyses_contract_excerpt_shape CHECK (jsonb_typeof(contract_excerpt)='object'),
	CONSTRAINT ck_analyses_hypotheses_shape CHECK (jsonb_typeof(hypotheses)='array'),
	CONSTRAINT ck_analyses_next_steps_shape CHECK (jsonb_typeof(next_steps)='array'),
	CONSTRAINT fk_analyses_run_id FOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_analyses_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE TABLE auth_sessions (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	user_id UUID NOT NULL,
	absolute_expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	revoked_at TIMESTAMP WITH TIME ZONE,
	CONSTRAINT pk_auth_sessions PRIMARY KEY (id),
	CONSTRAINT ck_auth_sessions_time CHECK (absolute_expires_at>created_at AND revoked_at>=created_at),
	CONSTRAINT fk_auth_sessions_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_auth_sessions_absolute_expires_at ON auth_sessions (absolute_expires_at);
CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);
CREATE TABLE refresh_tokens (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	session_id UUID NOT NULL,
	token_digest BYTEA NOT NULL,
	issued_at TIMESTAMP WITH TIME ZONE NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	consumed_at TIMESTAMP WITH TIME ZONE,
	CONSTRAINT pk_refresh_tokens PRIMARY KEY (id),
	CONSTRAINT ck_refresh_tokens_digest CHECK (octet_length(token_digest)=32),
	CONSTRAINT ck_refresh_tokens_time CHECK (expires_at>issued_at AND consumed_at>=issued_at),
	CONSTRAINT fk_refresh_tokens_session_id FOREIGN KEY(session_id) REFERENCES auth_sessions (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT uq_refresh_tokens_token_digest UNIQUE (token_digest)
);
CREATE INDEX ix_refresh_tokens_expires_at ON refresh_tokens (expires_at);
CREATE INDEX ix_refresh_tokens_session_id ON refresh_tokens (session_id);
CREATE TABLE audit_logs (
	id UUID NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	actor_user_id UUID,
	project_id UUID,
	action TEXT NOT NULL,
	outcome TEXT NOT NULL,
	request_id UUID NOT NULL,
	subject_id UUID,
	CONSTRAINT pk_audit_logs PRIMARY KEY (id),
	CONSTRAINT ck_audit_logs_event CHECK (action IN ('users.manage', 'roles.manage', 'permissions.manage', 'projects.manage', 'members.manage', 'audit.read', 'project.read', 'results.read', 'comparison.read', 'results.export', 'case.write', 'suggestions.create', 'run.execute', 'diagnosis.create', 'spec.import', 'bootstrap', 'login', 'logout', 'replay', 'password.change', 'project.archive', 'project.restore') AND outcome IN ('success','denied','failure')),
	CONSTRAINT fk_audit_logs_actor_user_id FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
	CONSTRAINT fk_audit_logs_project_id FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);
CREATE INDEX ix_audit_logs_history ON audit_logs (project_id, created_at DESC, id DESC);
