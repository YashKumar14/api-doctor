# AD-V10-PLAN-001 · V10 implementation sequence

Planning snapshot, 2027-01-02 IST. The participant-approved [V10 interactive reference](design/api-doctor-v10.html.html) governs visual and interaction acceptance for every slice. The supplied file has a doubled suffix and is untracked. See [inspection evidence](../evidence/02-plan.md#ad-v10-plan-001) for its fingerprint. Preserve it unchanged and arrange reviewed availability before relying on it in another checkout. Use [requirements](requirements.md), [architecture](architecture.md), [auth](auth-design.md), [storage](database-design.md) and the [current API](api.md) for trust boundaries. Proposed routes and migrations below require review before implementation.

## Branch decision

Keep PR #1 draft. Local main 42b8d9b contains B3b and lacks the B3c integration. B3c 33038ab and remote-tracking B4 a0b394b diverge at 3484235 (9 versus 3 unique commits). B4 adds standalone analysis models, evidence extraction, provider selection, tests and an integration proposal. It lacks later B3c changes. Both sides touched quality.yml, architecture, progress and evidence. Reconcile those deliberately, preserving hardened CI pins and independent evidence. Do not replace the B3c tree with B4.

1. Finish B3c manual acceptance, readiness review and SonarQube on approved equipment. Verify the exact final head including hosted checks, PostgreSQL, browser and isolation. The recorded 7f06a1c run does not certify 33038ab. Participant controls merge.
2. After acceptance and authorized integration, cut **feature/v10-1-shell** from updated main containing verified B3c. If main still lacks B3c, wait. Keep planning changes separate from the PR head. No B4 dependency for the shell.
3. Deliver reviewed slices in dependency order. At V10.8 port the reviewed B4 analysis and tests onto a fresh branch from the then-current accepted base, compare with B4's integration notes and rerun combined checks. Preserve both original branches. Recheck remote tips before branching. January 23 is at risk. Defer expansions before cutting verification.

## Source reconciliation

| Area | Reuse | Gap and disposition |
|---|---|---|
| Browser | frontend/main.tsx, api.ts, App.tsx, Management.tsx, ui.tsx and style.css already provide Query, Zod, identity, sample Lab, management and audit | Progress still lists adoption. Extend the existing provider and keys. Split hash navigation, generic resources and forms into scoped features. No second cache. |
| Backend | backend/api.py, auth/{routes,deps,management,admin,domain}.py, settings.py, correlation.py, storage/{access,repositories,history,services}.py | Keep versioned routers thin. Extract domain.py orchestration into injected services, use typed Pydantic responses in place of loose dictionaries and preserve Problem mapping, correlation and sanitized logging. |
| Import and editing | contracts/loader.py and schema.py, storage/codec.py, POST specs, GET specs/{id} with operations, POST cases with optional baseRevisionId, GET revisions/{id} | Storage accepts a narrower synthetic subset than the parser. Missing catalog, logical contract versions, names, approvals, full revision lists and saved standalone requests. GET cases returns IDs. Never assume parsed means executable. |
| Execution | auth/domain.py, execution.py, isolation.py, protocol.py, GET ready and POST runs | Only the pinned seed revision, operation and item1 route with normal variant pass. Handler records empty results. An async HTTP handler supplies neither durable jobs nor checked runs. Implement deterministic checks before claiming pass/fail or diagnosing. |
| Results | Case-scoped run pages, detail, comparison with download, one analysis per run | Need project history, summaries, individual export, diagnosis read and validated generation. B3c diagnosis returns an ID. B4's mock selection is separate. |
| Access | Live JWT/session, rotating refresh, role grants, project membership, Admin gates and audit_logs | No user extras, environment policy or free-form capability creation. Preserve server policy. Extend action constraints and attribution alongside each write. |

## Milestones and exit tests

Paths are relative to frontend/ or backend/ unless stated. New project routes use /api/v1/projects/{projectId}. Extend docs/api.md, schema models, fixtures and client validators together. Each slice inherits the gates below.

### V10.1 · Shell and current workflows — depends on B3c acceptance

1. In style.css and components/ui/ define Tailwind semantic surface, border, muted text, terracotta accent (#9c442f), focus, status, spacing, type, radius and icon tokens. Build Button, Field, Select, Badge, Alert, Dialog, Tabs, Table, Pager, empty and pending states. Use warm neutral surfaces, no blue theme, bordered striped rows, hover and keyboard focus, consistent icon boxes, labelled bottom-left paging and contained horizontal overflow.
2. Extract AppShell and feature navigation from App.tsx. Keep real sign-in, password change, sample Send and all Admin screens working. Top-right role menu contains Account and Logout. Show project context only on project pages. Handle no assignments, archived projects, denied deep links, nested Back with list state and confirmed draft discard. Overview initially uses authorized data only. No invented totals or dead navigation.
3. Extend api.ts keys by identity, project, resource, filters and cursor. Move typed hooks beside features. Preserve zero stale time and disabled retries, single-flight mutations, explicit invalidation, session cleanup and ignored late responses after switching scope. Keep credentials outside query data. Require fresh readiness on click and retain server checks. No API, dependency or schema changes planned.
4. Verify ui and App/Management tests with isolated QueryClients and browser.mjs. Check 1440, 791/790, 481/480 and 360 px. At 790 collapse two columns and show hamburger, scrim and close control. At 480 stack three columns and compact the account display. Test Escape, focus trap/return, screen reader labels, contrast, reduced motion, logout, refresh expiry, failed readiness and double clicks. Block on any auth or Send regression.

### V10.2 · Contract catalog — depends on 1

Add features/contracts, extend contracts/, auth/domain.py and storage/{schema,repositories,codec}.py. Add project contract metadata and immutable numbered imports via Alembic. Treat each existing specification ID as one concrete revision, never use format_version as revision number. Give each legacy spec its own parent without guessing lineage from names or paths. Enforce project-consistent foreign keys and unique parent plus revision number. Retain unique specification plus method plus path.

Add paged GET specs and explicit append-to-contract import with expected head. Return revision and operation IDs, safe metadata, actor and time. Accept bounded paste/file JSON or YAML through B2 only. Show operation list, normalized schema and contextual Open request/Create case. Reject unsupported documents atomically. Test two operations in one import, same path across methods and versions, concurrent appends, malformed and oversized files, remote refs, cross-project IDs and unchanged legacy joins. Never store raw imports for display.

### V10.3 · Editor and cases — depends on 2

Build features/editor and cases with storage/codec.py, repositories.py and case service. Resolve contract revision → operation → case → immutable revision → run on the server. Keep operation_id fixed on edits. A changed operation or new contract revision requires explicit duplication into a new case with provenance and review. Never rewrite old runs. Manual unbound cases stay disabled. Add project-unique normalized names, source, revision-specific approval events and actor/time. Backfill no inferred approvals. Define explicit reviewed seed eligibility before cutover.

Add paged case summaries, GET cases/{id}/revisions and a guarded approval command on the exact latest revision. Lock and compare base on save. Save & approve is atomic for authorized reviewed input. Edits invalidate eligibility of the new draft until approved. Historical views are read-only with View latest. For Save request propose a separate operation-bound saved definition and immutable versions, with no implicit case or dispatch. Review its persistence and run linkage before enabling standalone Send. Save as test case validates a named copy with checks in a dialog, stays in context and links to the result.

Use Params, Headers, Body and Assertions tabs, stable enabled rows, add/edit/remove and confirmed clear. Validate relative template match, allowed method, JSON object, required keys/values, case-insensitive duplicates, permitted headers, status, schema, JSON field and positive duration against strict codec bounds. Keep invalid test values where intentionally supported. Test row errors, duplicate names, stale saves, approval races, historical inspection, dirty navigation and zero execution from draft/edit mode. Unsupported keys and paths stay unavailable.

### V10.4 · Environments — depends on 2 and policy review

Add features/environments and project-scoped environment service/repository, versioned settings and list/create/edit/retire routes. Start with read-only approved fixture profiles until env.manage is reviewed, migrated into DB policy and explicitly granted. Store only approved registry keys and display metadata. Pin a safe version on future executions. Retire without deleting history. Preserve editor context on return, clear invalid selection. Test forged profile IDs, archived writes, stale edits, retirement and permission loss. No URL, credentials, secret reference or arbitrary delay.

### V10.5 · Checked execution — depends on 3 and 4

Extract admission and assertion services from auth/domain.py around execution.py, protocol.py and storage/history.py. First verify current restricted path. Separately review each synthetic registry mapping and worker payload before admitting additional revisions or missingField. Never send unconsumed inputs as if tested. Require saved, unchanged, approved eligible definition, authorized environment, run.execute and results.read. Recheck live access and archive after probing, before dispatch and before disclosure. No DB transaction across IPC.

Use one pending submission with elapsed time, accessible progress, locked duplicate actions and timeout/error/uncertain states. Stop waiting cannot prove cancellation. Reconcile history before manual retry. Retain current 201 response. Durable jobs, polling by job ID and confirmed cancellation need separate lifecycle, deduplication, restart and capacity review. No simulated completion or longer timeouts.

Persist run and ordered checks atomically. Evaluate exact status, actual-status schema, typed field equality and worker elapsed_us against inclusive threshold. Zero checks means unchecked. Execution errors never pass. Test threshold edges, invalid JSON, absent fields/schema, withheld content, rollback, revocation during IPC, disconnect, unavailable/restarted worker and saturation. Verify isolated workers, no redirects or outbound traffic, 5 s total, 2 concurrent, 30 starts/minute globally, 64 KiB body and 1 MiB decoded response ceilings.

### V10.6 · History and evidence — depends on 5

Extend storage/history.py, domain routes and features/runs and comparison. Add bounded project feed with stable cursor, recent runs, filters and scoped single-run evidence download. Reuse case history and comparison. Add indexes only after plan review. Run detail tabs are Overview, Response, Assertions, AI Diagnosis, Comparison and Evidence. Link to pinned revision. Rerun rechecks eligibility. Show start, duration, actor, environment and execution outcome separately from verdict.

Filter baselines and enforce identical revision, operation and specification IDs server-side. Separate regressions from safely comparable observation changes. Require results.read plus applicable comparison.read and results.export. Build allowlisted versioned JSON server-side, audit exports, render text only. Test restart, cursor boundaries, wrong baseline, cross-project substitution, denied export and synthetic sensitive markers in downloads, logs and caches.

### V10.7 · Suggested cases — depends on 3

Add suggestions service, mock provider, POST suggestions and features/cases review dialog for one or all operations. Bound batch size, pin each operation, require suggestions.create and case.write for saving. Validate structured positive, negative and boundary candidates through the draft codec. Show unsupported candidates explicitly. Persist only reviewed selections as attributed drafts via case APIs. Test minimum 1, malformed provider data, unsafe fields, project switches and zero dispatch. No paid key required.

### V10.8 · Diagnosis in run detail — depends on 6 and reviewed B4 reconciliation

Reuse B4 backend/analysis and tests/test_diagnosis.py. Extend storage/history.py and GET/POST runs/{id}/diagnosis with typed sanitized results. Require results.read and diagnosis.create for creation. Read existing analysis under current read rights. Load scoped failed checks and pinned excerpt, release transaction, rank bounded signals with mock/fallback, reauthorize and insert once under unique run_id. Return the winner on races. Keep one stored result unless history policy changes. Show verified facts separately from hypotheses, next checks, source, actor and time. Test outage, invalid ranking, timeout, concurrent creation, reload, Viewer denial of creation, archive and permission changes. No verdict edits or automatic reruns.

### V10.9 · Administration and audit — existing screens land in 1, extensions require policy review

Split Management.tsx into features/admin and account. Extend auth/management.py, admin.py, storage/access.py and schema.py. Support project settings, archive/restore, user lifecycle, role grants, supported permission descriptions, paged audit and assignment from either project or user detail. Show inherited versus additional rights. Until approved show effective role rights only. Proposed additive grants use a unique membership and project-permission pair with scope constraints, revoked with membership and checked live. No global user overrides, arbitrary code aliases or system grants. Review role disable semantics before adding them.

Enforce current global Admin plus reserved action on every management read/write, protect built-ins and last Admin. Use server UTC timestamps and actor IDs, localize display with zone, expose unknown legacy attribution honestly. Audit success atomically with changes and record sanitized denial/failure independently. Test every non-Admin role by direct calls, custom escalation, concurrent revocation, inactive accounts, session invalidation and audit pagination.

## Shared acceptance and review boundaries

- Apply V10 required indicators, labels and placeholders, contextual touched-field errors linked to controls, valid changed data only for form submission, pending locks, destructive confirmation and keyboard-safe modal behavior to every screen. Provide loading, empty, error, retry for reads, disabled reasons and success announcements. Never render untrusted HTML.
- Reject browser live fetch, arbitrary destinations, production execution, remote OpenAPI imports/references, PUT/PATCH/DELETE/HEAD/OPTIONS target methods and unrestricted manual schemas. Separate security approval requires destination and egress enforcement, redirect/DNS protections, credential handling, limits, isolation verification and negative tests. UI permission or confirmation alone is insufficient. Preview identities, scenario generators, custom responses, timers and client-side verdict logic are excluded. Live AI remains disabled.
- For every slice update configuration examples and README where relevant. Validate environment bounds at startup. Retain loopback Host/Origin, least privilege and redaction before persistence, logs, export and AI. Run pytest contract/denial tests, PostgreSQL upgrade, rollback, re-upgrade and restore on disposable data, concurrency, Vitest/RTL, strict types, lint, build and Playwright on permitted equipment. Verify immutable IDs and run contents before/after migration.
- Record exact-head results against [readiness](production-readiness.md) and AGENTS.md including startup/recovery, dependency and artifact review, Python XML and frontend LCOV. Require SonarQube zero new issues, all hotspots reviewed, ≥80% new-code coverage and ≤3% duplication. Missing evidence blocks release. No milestone is certified by this plan.
- Label latency in every view and export as local synthetic fixture execution plus IPC. Keep browser waiting time separate.
