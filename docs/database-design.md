# B3a PostgreSQL design — approved

**B3c implementation.** Migration 0003 adds [owner-only retention](storage.md#b3c-maintenance) and a global audit index. Migration 0002 retains all 17 tables. It grants doctor_app single-name credential lookup and constrained account writes, role assignment, label edits and audit reads. Protected role and last-active-Admin triggers supplement serialized service mutations. See [storage](storage.md) and [local API](api.md).

Drafted and approved by the participant on 2026-12-30 (IST). This specifies future B3b work under the [approved architecture](architecture.md) and [MVP requirements](requirements.md). B1 still uses process memory. B2 parses offline. No migration or database has been run.

## Authentication extension (approved 2026-12-30)

[B3a-auth](auth-design.md) adds nine auth/RBAC/audit tables and actor attribution before B3b, superseding single-operator and single-project assumptions, the original seed/migration order and unscoped repository examples below. All domain queries are scoped to an explicit project authorized by current Admin assignment or scoped membership; the initial local admin and original fixed fixture revision are created through protected bootstrap, never a default password. Fixed role/permission seeds are created by migration. Follow the extension for migration order, grants, session handling and acceptance tests. Existing domain constraints, comparison and worker isolation remain unchanged. Domain routes must not be exposed without authorization after persistence cutover.

## Identity and ownership

~~~mermaid
erDiagram
    PROJECT ||--o{ SPECIFICATION : owns
    SPECIFICATION ||--|{ OPERATION : defines
    OPERATION ||--o{ TEST_CASE : supports
    TEST_CASE ||--|{ REVISION : versions
    REVISION ||--o{ RUN : pins
    RUN ||--o{ ASSERTION_RESULT : records
    RUN ||--o| ANALYSIS : explains
~~~

The immutable operation rows together form the specification snapshot. Reimporting identical bytes creates a new specification and new operation IDs. A case belongs to one operation forever. Editing creates a new revision. A baseline is an existing run ID selected by the caller. Following its foreign keys recovers the exact checks, request and contract. No mutable baseline flag or stored comparison is needed.

## Proposed PostgreSQL definitions

Every table includes `id uuid PRIMARY KEY` and `created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP`. Generate UUIDv4 in the application except for migration seeds. Use UTC sessions and serialize UTC instants. Supply run creation time at dispatch to preserve B1 history ordering. All columns below are required unless marked nullable. Each arrow denotes a UUID foreign key to the parent's primary key with UPDATE and DELETE RESTRICT. Use named constraints. All listed choices and ranges are database CHECK constraints.

| Table | Additional columns | Constraints |
|---|---|---|
| projects | slug text, name text, updated_at timestamptz, archived_at timestamptz nullable | Unique normalized immutable slug (seed `local`, not fixed); bounded nonempty synthetic name; archived timestamp null for active projects |
| specifications | project_id → projects, format_version smallint | format_version = 1 for the normalized snapshot codec |
| operations | specification_id → specifications, method text, path text, contract jsonb | Unique (specification_id, method, path). GET or POST. Path starts with /. Contract is an object |
| test_cases | operation_id → operations | Identity only. Latest revision is derived |
| revisions | case_id → test_cases, revision_number integer, input jsonb, checks jsonb | Unique (case_id, revision_number). Number ≥ 1. Input is an object and checks an ordered array |
| runs | revision_id → revisions, variant text, elapsed_us bigint, status smallint nullable, safe_body jsonb nullable, verdict text, error_code text nullable | elapsed_us ≥ 0. Variant normal or missingField. Verdict pass, fail, unchecked or error. Apply the row rules below |
| assertion_results | run_id → runs, check_index integer, passed boolean, expected jsonb, actual jsonb, reason text nullable | Unique (run_id, check_index). Index ≥ 0. Optional reason restricted to approved codes |
| analyses | run_id → runs, source text, contract_excerpt jsonb, hypotheses jsonb, next_steps jsonb | Unique run_id. Source mock, fallback or live. Excerpt is an object and both lists are arrays |

Use `jsonb_typeof` for container checks. Enforce the following two mutually exclusive run states, with explicit null tests to avoid SQL UNKNOWN passing a CHECK.

- Completed response requires a non-error verdict, non-null HTTP status 100–599 and null error_code. Body may be omitted.
- Error requires verdict error, SQL NULL status and safe_body, and a non-null code in timeout, transport, response_limit or encoding. No invented fixture status.

Use SQL NULL for absent body and JSON null for an observed null. Preserve this distinction when binding and reading JSONB, including a presence flag in read queries. Proposed reason codes include `missing`, `mismatch`, `invalid_json`, `missing_schema` and `withheld`. Use JSON null plus a reason for missing or withheld observations. Never infer equality by comparing redacted placeholders.

**Indexes.** Primary and unique indexes cover ID lookup, operation lists, latest revision by reverse scan, ordered results and one diagnosis per run. Add B-trees on specifications(project_id, created_at DESC, id DESC), test_cases(operation_id, created_at DESC, id DESC) and runs(revision_id, created_at DESC, id DESC). This covers all remaining child keys. History joins revisions and sorts across versions. Measure before duplicating case_id on runs or adding JSON indexes.

**Enforcement.** Grant the application SELECT and INSERT on append-only records, SELECT/INSERT and narrowly scoped UPDATE of name, updated_at and archived_at on projects; no DELETE or slug mutation. Project writes require Admin authorization and audit; retain historical rows. Use a separate migration owner. For case locking grant only the minimum column UPDATE privilege required for row locking and block actual case updates with a rejecting trigger. Foreign keys alone cannot enforce nonempty child sets, check coverage or verdict consistency. Validate these in the sole transactional writer. Never edit or delete historical rows through the API.

## Snapshot and disclosure policy

- Accept bounded synthetic input only. Use [B2 parse_contract](../backend/contracts/__init__.py) before opening a write transaction. Encode request schema or absence, body_required and responses ordered by integer status as an array of records. Preserve absent schemas. Encode sorted properties and required names, item schemas, scalar types, typed enum values and inclusive bounds. Use a schema node dictionary inside each operation contract to share repeated subtrees, deduplicate within that operation and enforce an aggregate encoded byte budget before insertion. Revalidate node IDs, acyclicity, limits and types on read. Reject unknown versions.
- Store only reviewed synthetic paths, property names, enum literals and safe values. Never store upload bytes, examples, descriptions, imported origins, extensions, credentials, cookies, arbitrary headers, raw responses, prompts or provider payloads. B2 parsing alone does not establish disclosure safety. Reject the entire import if safe projection would alter validation semantics. A safe unregistered operation stays view-only. Keep the disclosure policy independent of dispatch eligibility.
- Validate path, query, headers, optional body, check pointers and expected values against the fixture policy before saving. Preserve deliberate schema violations such as quantity 0 when transport-safe. Revalidate before dispatch. Evaluate assertions on complete transient evidence, then retain only approved projections. Strip sensitive data before logs, storage, model input and export. Disable SQL parameter logging and return generic errors. Treat stored text as untrusted on display.
- Restrict database access to the backend and migration job on the private backend network. Keep credentials outside Git. Workers get neither database access nor credentials.

## SQLAlchemy boundaries and transactions

ProjectRepository lists authorized projects, creates unique normalized slugs, updates metadata and archives/restores projects with audit. Admin is global; non-admins need membership and permission. Scope each domain repository to an explicit project ID and join through the parent chain; do not compare runs across projects. Archive gates all new domain mutations/admission (including Admin), retains read/export, and never deletes data. Serialize lifecycle changes against new admissions as described in [auth design](auth-design.md).

Use one short-lived AsyncSession per unit of work. The service owns begin, commit and rollback. Repositories flush under that transaction and return detached typed snapshots. Keep ORM objects, SQL exceptions and lazy loads inside storage. Never hold a connection through worker execution or model calls.

| Repository | Responsibility |
|---|---|
| SpecificationRepository | Insert a complete validated import, load a specification and resolve operation identity within the explicitly authorized project |
| CaseRepository | Create case with first revision, lock and append, list latest per case and load pinned revisions |
| RunRepository | Save a final run with results, read history pages and load both comparison inputs |
| AnalysisRepository | Look up or insert one validated diagnosis for a failed run |

1. **Import.** After parsing and projection, insert specification and all operations in one transaction. Reject empty sets and duplicate method/path pairs. Roll back on any error. Return generated IDs only after commit. No raw staging table.
2. **Save.** Insert a case and revision 1 together. For edits at READ COMMITTED, lock the case row with SELECT FOR UPDATE, then read the highest revision_number in a fresh statement. Require the same operation and exact latest baseRevisionId. Return 404 for an unknown case, 409 for a stale base and 422 for an operation change. Append latest + 1. The unique constraint backs up serialization. Two edits from one base yield one success and one conflict. Old revisions remain runnable if still compatible.
3. **Execute.** Load and validate the pinned revision, operation and specification. End the read transaction. Apply all existing execution gates. Admission rejection creates no run. Time only local fixture execution plus IPC using a monotonic clock. Change the B1 timing handoff from floating milliseconds to integer microseconds, rounding nanoseconds up so a threshold overrun cannot round down to a pass. Convert to milliseconds only for the wire response. Compare against maxMs × 1,000 inclusively. Evaluate each check independently in memory.
4. **Record.** Insert run and every projected result in one new transaction. A complete checked run requires exactly indices 0 through N−1 in revision order. All true gives pass, any false gives fail. Zero checks gives unchecked. Execution errors have no results. Return 201 only after commit, including recorded execution errors. On failed writes roll back and return 503 indicating execution occurred and history could not be confirmed. For uncertain commit outcomes reconcile by the preallocated run UUID. Never redispatch automatically. A crash between dispatch and commit can lose history.
5. **Diagnose.** Reuse an existing analysis for a failed run. Otherwise derive observations from stored failed results, prepare only a safe excerpt and validate hypotheses and next steps separately. Insert with conflict handling on run_id and reread the winner. Concurrent requests may duplicate computation. Keep live generation disabled.

## History, comparison and export

For GET /runs resolve the optional cursor UUID within the requested case. Reject unknown or foreign cursors with 404. Order by (created_at, id) descending across revisions, restrict to tuples strictly below the cursor and fetch 51. Return at most 50 with the last returned UUID as next only if another row exists. Fetch results ordered by check_index after paging runs. Newer inserts appear on refresh.

Resolve both run IDs within the authorized project. Return 404 if missing and 409 unless revision, operation and specification UUIDs all match. A variant change is allowed. Only pass → fail is a regression. Preserve errors separately. Compare nullable statuses and aligned passed flags by index. `changedChecks` lists pass/fail flips when both outcomes exist. Separately, `changedObservations` lists evaluated check indices where safely disclosed actual values differ, even if pass/fail is unchanged. Use typed structural equality and distinguish missing from JSON null; withheld/redacted observations are incomparable, never reported as equal or changed. No comparison may disclose unsafe evidence. Report schemaChanged as null when absent or unevaluated, otherwise true if any schema outcome changed. For example, a passing normal run followed by a missingField failure on the same revision is a regression. An edited revision is incomparable even if its checks look identical.

Build one allowlisted Comparison DTO for display and JSON attachment. Include both sanitized Run projections, ordered results, regression, statusChanged, schemaChanged, changedChecks and changedObservations. Omit raw contracts, input secrets, database metadata and analysis text. Reapply disclosure policy on reads and fail closed if a snapshot is unsafe.

## Seed, cutover and lifecycle

1. **Alembic baseline.** Review generated DDL offline first. Create all identity, project, domain and audit tables in the dependency order in [auth design](auth-design.md). Create constraints with tables, then secondary indexes, immutability guard and separate minimal auth grants. Seed project and role/permission definitions in the migration transaction; seed actor-attributed domain records during protected bootstrap using fixed IDs and frozen version-1 data (see auth design). Run a single migration job before API readiness. Fail closed on schema mismatch or an incomplete seed.
2. **Seed.** After verified schema and local project seed, protected bootstrap creates the initial global Admin assignment and inserts one specification, GET /items/1 with the B1 integer id and quantity 200-response schema, one case and revision 1 with empty path/query/headers, absent body and empty checks. Preserve B1 revision UUID `00000000-0000-4000-8000-000000000001`. No fabricated history. Repeated startup verifies the bootstrap seed without recreating it; other projects may be created later via Admin UI/API; archived seed is not recreated. before bootstrap, keep protected API unavailable.
3. **Cutover.** Replace [api.py](../backend/api.py) seed lookup, dictionary assignment and lookup with repositories. Preserve /seed and run response shapes. Process-local runs expire on restart. Propose no backfill or dual writes. Storage failures must never fall back to in-memory success.
4. **Isolation.** Resolve the exact method/path against the compiled registry at read and dispatch. Persist no enabled flag, socket, target URL or trusted worker identity. Only item1 and normal are supported by [B1 protocol](../backend/protocol.py). Keep [ready()](../backend/execution.py), verified boot IDs, socket ownership/mode, isolated probes, capacity, rate limits, timeout and worker validation mandatory. Database readiness can only further restrict Send. Never add TCP fallback. Windows verification remains pending.
5. **Retention.** Retain sanitized data across restarts until explicit local reset. Stop writers, confirm the dedicated target and loss of baselines, offer a protected backup, then recreate only the dedicated demo database and upgrade through the seed. Keep reset outside HTTP. External exports and backups require separate deletion.
6. **Downgrade.** On disposable databases only, remove grants and guards, then drop child tables first in exact reverse creation order with their indexes and constraints. Avoid broad CASCADE. Baseline downgrade destroys history. For later upgrades back up first, rehearse restore, stop on failure and restore the compatible schema and application together if required.

## Deferred B3b verification

Use isolated disposable PostgreSQL databases and separate connections for concurrency. Keep worker calls mocked for storage tests. Run real isolation verification separately. These are proposed checks, all pending.

| Scenario | Required observations |
|---|---|
| Fresh upgrade, restart, downgrade, re-upgrade | Correct head, one stable seed, grants and constraints present, history survives restart, empty application schema after downgrade, clean reseed |
| Atomicity and integrity | Force failure on final operation and final result. No partial parent or children. Reject orphan keys, duplicate identities, invalid states and attempted mutations |
| Snapshot round trip | Equivalent JSON/YAML, shared references, sorted checks by original index, bounds, absent body versus JSON null, missing fields, unsafe projections and size limits |
| Concurrent edits and diagnosis | One append and one 409, unchanged baseline, one analysis row, no lock held during dispatch |
| Run outcomes and failures | All verdicts, exact threshold and just above, storage outage before and after dispatch, no automatic retries, closed gate produces no run |
| History and export | More than 50 tied timestamps across revisions, no gaps or duplicates on fixed data, foreign cursor rejected, variant comparison and edited revision rejection, observations changed despite unchanged verdict, withheld observations excluded, identical safe UI/download data, no seeded secret markers in any sink |
| Reset and recovery | Explicit disposable reset removes baselines, restores only seed and leaves unrelated databases intact. Rehearse backup recovery |

## Approved decisions

- **Projection and size.** Use a reviewed synthetic vocabulary and a 1 MiB aggregate encoded contract cap in addition to the upload limit. This can reject otherwise parseable B2 documents. A shared specification dictionary would reduce duplication but complicate independent operation reads.
- **Fixture coverage.** B2 currently accepts literal paths. The planned templated GET, POST execution, parameters and missingField require separate parser, registry and worker work. The schema reserves future variants without enabling them.
- **Comparison semantics.** Keep changedChecks for pass/fail flips and add changedObservations for comparable, sanitized observed values that change without necessarily changing verdict. An error contributes no unevaluated check indices. Status comparison treats null versus an integer as changed.
- **Cutover and durability.** Accept discarding ephemeral B1 runs and the dispatch-to-commit gap. Durable execution tracking would require a separate attempt lifecycle and recovery policy.

B3b must include the approved auth extension's schema and verification criteria. B3b implementation remains gated on passing B1 Windows/Docker isolation verification and B2 parser/runtime/regression checks. No database migrations or runtime tests have been executed by this approval.

## Implementation status — 2026-12-31

B3b now implements the internal baseline. See [storage notes](storage.md) and [verification results](../evidence/03-build.md#b3b-storage-verification). The dedicated Unix socket supersedes the proposed private database network. HTTP cutover and enforcement of authenticated end-user sessions remain deferred to B3c.
