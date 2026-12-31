# API Doctor architecture — approved

**B3c implementation.** FastAPI controllers in backend/auth share live-session dependencies and transactional storage. The browser uses one TanStack Query client, Zod validation and memory-only bearer credentials. Project reads and management have separate guards. The API requires PostgreSQL and a signing secret. Only the verified sample reaches the worker.

P1 design against the [approved requirements](requirements.md). One seeded sample project, administrator-created additional local projects and synthetic data; the original single-operator/single-project assumptions are superseded by the approved authentication/RBAC extension. The participant approved P1 for implementation on 2026-12-30 IST with the following B1 acceptance gates. The interfaces and tests below are planned, not implemented.

## Approval conditions

- Before enabling Send, verify the isolated worker design on Docker Desktop for Windows: socket permissions, blocked IPv4/IPv6 socket creation and worker-loss recovery. If isolation or compatibility cannot be demonstrated, keep execution disabled and report the blocker; no TCP or unrestricted transport fallback.
- Label and document the measured latency as local synthetic fixture execution plus IPC, not external network latency. The UI, README and any timing assertions must make that scope clear.

Live AI calls and public hosting remain deferred. No runtime verification is implied by this approval.

## Authentication and authorization extension (approved 2026-12-30)

See [B3a-auth design](auth-design.md) for detailed identities, JWT and rotating opaque refresh sessions, role/permission scopes, audit, protected bootstrap, endpoints, and project authorization tests. Keep local-only hosting, synthetic targets, same-origin checks and worker isolation. Passwords and session secrets never reach the worker or AI provider. The B1 scaffold is temporary and does not provide user authentication; the persistent API must not expose unauthenticated domain endpoints. B3b adds the identity-schema and ownership baseline; B3c implements and verifies auth and RBAC before persistence-backed API access. The sole global Admin role manages users, roles, permissions, projects and memberships in-app and can access all projects. Developer, Tester, Viewer and custom roles are project-scoped only. All domain routes, query keys and repository operations are project-scoped; archived projects are read-only until restored by Admin. Keep isolation and global execution caps independent of role and project. React login, access control UX and auth-cache invalidation follow the same feature-based frontend standards. Public hosting still requires a separate security review.

## Boundaries and deployment

| Component | Owns | Boundary |
|---|---|---|
| frontend/ | React, TypeScript, Vite, Tailwind and planned TanStack Query views for import, request editing, review, history and comparison | Use typed API access, feature-scoped query/mutation hooks, reusable UI primitives, semantic CSS tokens, accessible forms and text-only evidence. Keep local drafts in memory; separate them from query-cached server state. Never automatically retry execution mutations or enable Send based on stale readiness. Never contact the target directly. |
| backend/api | FastAPI routes, strict Pydantic wire types, orchestration, admission limits | Serve built UI and /api/v1 on the same loopback origin. Validate Host and Origin, require JSON for mutations except spec upload, reject cross-origin writes and disable permissive CORS. Require current principal and project permissions for persistent domain APIs. |
| backend/auth (planned) | Account, session, role/permission and membership services; reusable FastAPI dependencies | JWT validation, live session and scope checks, deny by default; no token forwarding or secrets in logs. |
| backend/contracts | Bounded parser, normalized operations, local reference resolution and response validation | No URL loader. Map imported operations to a compiled fixture registry by exact method and path. Unmatched operations are view-only. |
| backend/execution | Admission, worker protocol, monotonic deadline and response capture | Accept only a typed fixture key and validated input. No database credentials inside workers. |
| demo-api/ | Standalone FastAPI fixture package loaded inside each worker | No listening HTTP port. Variant comes from the run envelope, never a global toggle. |
| backend/assertions | Pure checks over immutable contract, case and complete response | No model, database, clock access or network. Elapsed time supplied by executor. |
| backend/privacy and backend/analysis | Safe evidence projection, mock suggestions and diagnosis | Only sanitized typed projections cross into analysis. No dispatch or verdict mutation capability. |
| backend/storage | SQLAlchemy repositories, transactions, comparisons and JSON export | PostgreSQL holds sanitized snapshots. Alembic owns schema changes. |

### Transport decision and threat model

Compose publishes only the API on host loopback. Keep PostgreSQL on an internal backend network without published ports. Use two single-job worker slots with network_mode set to none, each reached through its own shared Unix socket volume. The worker listens on that socket alone. Mount only the required socket volume and read-only fixture code, drop capabilities, run unprivileged and exclude host sockets, secrets and database volumes. Use a bounded length-prefixed JSON protocol with strict types in both directions. No generic proxy or caller-supplied socket path.

Each worker maps an enum to a fixed route, builds the request against a constant synthetic origin and calls the fixture through an in-process ASGI adapter. Use HTTPX request construction with environment proxies disabled and redirects off. Count response chunks at ASGI send before any buffering. Accept identity encoding only. Reject excess bytes immediately. No TCP transport fallback. Treat 3xx as a response and discard Location. Never consult DNS, spec servers, forwarded hosts or absolute URLs. Deny network socket creation for IPv4 and IPv6 in worker sandbox policy as defense in depth. Fail readiness if isolation or the socket handshake fails.

This design adds socket setup and Linux container requirements. It measures fixture execution plus local IPC, excluding real network latency. It avoids an exception for private container addresses. Before B1 acceptance, demonstrate socket permissions, denied IP sockets and recovery from a killed worker on Docker Desktop or Linux. A failed isolation check disables execution.

| Risk | Control and failure behavior |
|---|---|
| Untrusted contract | Stream at most 1 MiB. Use safe JSON/YAML parsing with depth 32, reject duplicate keys, YAML aliases, custom tags and cycles. Count expanded schema occurrences before materialization, stop above 10,000. Resolve only local components/schemas pointers, including checks on unused definitions. Reject unsupported validation keywords with a pointer. Commit only after full validation. |
| Target substitution | Validate at save, dispatch and worker entry. Allow typed parameters only, encode values once, reject unknown headers, path overrides and origin changes. Imported examples and servers never supply executable values. |
| Exhaustion | One API process per instance atomically reserves one of two slots and a start in a rolling 60-second window of 30. Reject excess immediately. Bound request body to 64 KiB serialized UTF-8 and decoded response to 1 MiB. Apply a 5-second total dispatch deadline. Cancel and recycle stuck workers before reuse. |
| Leakage | Accept only fixture-approved field names and safe synthetic values for saved cases. Reject credentials, cookies and unknown sensitive inputs. Strip examples, free text and extensions from imported projections. Keep raw bodies transient. Project known safe fields before storage, display, export or model use. Omit uncertain values. Log only request ID, route template, outcome and timing. Suppress raw validation errors and access query strings. |
| Prompt or markup injection | Treat all strings as data. Render escaped text, validate model output against closed schemas and allowed evidence references. No HTML, tools or model-directed calls. |

## Fixture and execution flow

1. Import equivalent OpenAPI 3.0.x JSON or YAML. Support GET and POST, JSON bodies, object properties, arrays, scalar types, required fields, enums and numeric bounds. Normalize to a typed tree. Preserve required names and bounds when resolving acyclic references. Reject unsupported constructs atomically.
2. Bundle GET /items/{id} with integer id and 200/404, plus POST /items with integer quantity ≥ 1 and 200/400. Success requires integer id and quantity. Errors require a code from a fixed enum. Support optional boolean query verbose and header X-Demo-Mode with value compact or full. The missingField variant omits quantity on POST success. These are planned fixtures.
3. Select an operation. Generate or manually edit a draft, save a revision, then explicitly run. A manual Send may create a case with no checks and record an unchecked response. Enforce transport constraints independently of input schema validity so quantity 0 can reach the fixture.
4. Load the pinned revision, verify registry compatibility, reserve capacity and time from dispatch through final body read using a monotonic clock. Validate the worker reply. Release capacity on every exit after worker cleanup. Never retry a POST automatically.
5. Evaluate checks in memory, project safe evidence, then atomically save run and results before returning. If storage fails, report that history was not saved. Never imply that the fixture did not run.
6. Select a stored baseline and rerun the same revision with missingField. Compare by revision, operation and specification identity. Variant is run context. Export the same comparison object shown by the UI.

## Data model

See the [approved B3a PostgreSQL design](database-design.md) for constraints, transactions, comparison semantics and migration checks.

~~~mermaid
erDiagram
    PROJECT ||--o{ SPECIFICATION : owns
    SPECIFICATION ||--|{ OPERATION : defines
    OPERATION ||--o{ TEST_CASE : supports
    TEST_CASE ||--|{ REVISION : versions
    REVISION ||--o{ RUN : executes
    RUN ||--o{ ASSERTION_RESULT : records
    RUN ||--o| ANALYSIS : explains
~~~

Use UUID primary keys, non-null parent foreign keys and UTC creation times. Seed one sample project, allow Admin to create more, and scope domain access to the selected authorized project. Specifications are immutable normalized snapshots. Enforce unique (specification, method, path), (case, revisionNumber) and (run, checkIndex). Revisions hold ordered checks and sanitized request JSON. Edits append a revision under a case lock. Reject stale edits. Store variant, elapsed microseconds, nullable status, safe body, error code and verdict on each run. Results retain expected, observed and outcome by check index. Analysis has a unique run reference and source label. Compute comparisons on demand. Keep history across restarts until explicit local reset.

## HTTP contract

All routes under /api/v1. JSON unless indicated. IDs in paths are UUIDs. POST returns 201 for creation and 200 for computation. Types below describe wire values using TypeScript notation. Reject extra keys and coercion. JSON means a finite JSON value, UUID and Pointer are strings validated as UUID and JSON Pointer respectively. Map means a string-keyed JSON object.

~~~ts
type Operation = { id: UUID, specId: UUID, method: "GET"|"POST", path: string,
                   executable: boolean, contract: Map }
type Input = { path: Map, query: Map, headers: Record<string,string>, body?: JSON }
type Check = { kind: "status", equals: number } | { kind: "schema" }
           | { kind: "field", pointer: Pointer, equals: JSON }
           | { kind: "latency", maxMs: number }
type Draft = { operationId: UUID, input: Input, checks: Check[] }
type Revision = Draft & { caseId: UUID, revisionId: UUID, revisionNumber: number }
type Suggestions = { source: "mock"|"live", cases: {
  category: "positive"|"negative"|"boundary", draft: Draft }[] }
type Result = { index: number, passed: boolean, expected: JSON, actual: JSON,
                reason?: string }
type Run = { id: UUID, revisionId: UUID, variant: "normal"|"missingField",
  createdAt: string, elapsedMs: number, status: number|null, safeBody?: JSON,
  verdict: "pass"|"fail"|"error"|"unchecked", results: Result[],
  error?: "timeout"|"transport"|"response_limit"|"encoding" }
type Diagnosis = { runId: UUID, source: "mock"|"live"|"fallback",
  observations: Result[], contractExcerpt: Map, hypotheses: string[], nextSteps: string[] }
type Comparison = { baseline: Run, current: Run, regression: boolean,
  statusChanged: boolean, schemaChanged: boolean|null, changedChecks: number[], changedObservations: number[] }
type Problem = { code: string, message: string, requestId: UUID, pointer?: Pointer }
~~~

| Route | Input | Success |
|---|---|---|
| POST /specs | Raw application/json or application/yaml | 201 {specId: UUID, operations: Operation[]} |
| GET /specs/{id} | None | {specId: UUID, operations: Operation[]} |
| POST /suggestions | {operationId: UUID} | 200 Suggestions |
| POST /cases | Draft | 201 Revision |
| GET /cases | None | Revision[] of latest versions |
| POST /cases/{id}/revisions | {baseRevisionId: UUID, draft: Draft} | 201 Revision, same operation |
| GET /revisions/{id} | None | Revision |
| POST /runs | {revisionId: UUID, variant: "normal" or "missingField"} | 201 Run including completed execution errors |
| GET /runs | caseId UUID, optional cursor UUID | {items: Run[], next: UUID or null}, newest 50 first |
| GET /runs/{id} | None | Run |
| POST /runs/{id}/diagnosis | Empty object | 200 Diagnosis for a failed run, reuse saved analysis |
| GET /comparison | baselineId and currentId UUIDs | Comparison, add download=true for JSON attachment |

Return Problem for API failures. Use 400 malformed input, 404 unknown ID, 409 stale revision or incomparable runs, 413 oversized input, 422 unsupported contract or invalid case, 429 capacity or rate exceeded with Retry-After, 503 unavailable worker, storage or generation, and 500 unexpected failure. Fixture status lives inside Run. No invented HTTP status on transport failure.

## Verdicts and AI

Evaluate every check independently on a complete response. Match integer status exactly. Select the schema for the actual status and JSON media type. Missing schema, invalid JSON or a missing required field fails schema validation. Field equality uses JSON Pointer and structural equality with no coercion, unordered object keys and ordered arrays. Missing differs from null. Compare elapsed microseconds to maxMs × 1,000 inclusively before display rounding. Require nonnegative integer thresholds. Any failed check fails the run. Zero checks yields unchecked. Incomplete execution yields error with no evaluated checks.

Only pass to fail sets regression. Report errors separately. Compare aligned check outcomes and safe evidence by index, and compare schema check outcomes separately (null if absent or unevaluated). `changedChecks` records pass/fail flips; `changedObservations` records differing comparable, safely disclosed actual values even when pass/fail is unchanged. Missing differs from JSON null; withheld or unevaluated values are incomparable. Reject different revisions even if their text matches.

Mock generation reads the selected normalized operation and proposes 2, 0 and 1 for quantity with expected 200, 400 and 200 plus schema checks. Validate category coverage, operation identity, input policy and checks before showing labeled editable drafts. Discard without persistence. Invalid suggestions leave manual editing available. Diagnosis takes only failed results and a safe contract excerpt. Server constructs observations. The provider supplies only hypotheses and actionable next steps. Invalid or unavailable output falls back to deterministic evidence and a field or status inspection step. Keep live OpenAI disabled with zero spend pending model selection and enforceable budget approval. No public hosting until access, retention and isolation are reviewed.

## Delivery and verification plan

| Milestone | Acceptance gate |
|---|---|
| B1 through Jan 1 | Scaffold UI, backend and worker. Use a seeded synthetic operation and in-memory repository for one end-to-end request. Document real commands and prove isolation before enabling Send. |
| Jan 2–8 | Add revised Alembic baseline, protected bootstrap, authentication/RBAC, project management and audit, then integrate import, cases, execution, checks and history. Test fresh upgrade, rollback on disposable data, re-upgrade, restart persistence, foreign keys and atomic rejection against PostgreSQL. Run migrations once before API readiness. Back up before later upgrades and restore on destructive failure. |
| Jan 9–15 | Add mock generation, diagnosis, comparison and export. Review security and run end-to-end tests. |
| Jan 16–22 | Verify clean-clone Compose setup, migrations, reset instructions, API docs, CI and release smoke test. Preserve evidence for each stage. |

- U1.1–2, pytest integration: exercise 404, timeout, worker loss, equivalent imports, unsupported references and no partial writes. Verify no IP traffic for redirects, injected hosts, private or metadata targets and changed DNS. Test all approved caps exactly at and just beyond each limit using a controlled clock and concurrent jobs.
- U1.3–5, pytest and Vitest/React Testing Library: preserve invalid quantity, reject malformed suggestions, ensure editing never dispatches, exercise every verdict including missing versus null and threshold equality. Seed secret markers in headers, cookies, query, payloads and examples. Inspect all sinks including failure logs and mock inputs.
- U1.6–7, Playwright and PostgreSQL: keyboard-only import, generate, edit, run, restart, switch variant, fail schema, diagnose, compare and verify downloaded JSON. Reject edited baselines. Reset and repeat. GitHub Actions should lint, typecheck, test and build with mock AI only.

The participant approved the architecture; the B1 isolation and latency gates above remain unverified until implementation.

## Frontend engineering standard

During frontend integration after B1/B2 verification, migrate initial fetch/useEffect server state to TanStack Query, provide reusable data-driven components and semantic Tailwind/CSS design tokens, test accessible responsive layouts and UI states, and preserve the worker gate. Follow [AGENTS.md](../AGENTS.md) for the engineering quality criteria. This is a planned integration, not a dependency already installed.

## B3c final review

The authenticated persistence path supersedes the anonymous scaffold. The browser uses a single TanStack Query client, identity and actor/path keys, mutation invalidation and zero inactive query retention. Session events clear the client. Polling can lag authorization changes. The server checks live identity and current database grants independently. Execution rechecks results.read and run.execute after the worker probe. The PostgreSQL connection is released before IPC. Worker socket ownership, boot verification, fixture identity and global limits remain mandatory.

Maintenance runs separately as the migration owner. The API never receives purge privileges. See [storage operations](storage.md#b3c-maintenance) and [security review](../evidence/05-review.md).

## Independent U1.5 failure diagnosis

The tracker had no named B4 milestone at 3484235. Frontend integration was the next listed item after B3c. The January 9–15 plan includes diagnosis. The participant selected this independent slice on feature/b4-diagnosis while B3c runtime verification is pending. It does not replace the other roadmap work.

### Boundaries

- The existing scoped POST diagnosis handler calls Analyses.diagnose. That repository checks permissions and a failed verdict, inserts one fallback per run with conflict handling, audits access and returns an analysisId. Its API and schema are unchanged here.
- The independent async function `analysis.diagnose(run, revision, provider=None)` accepts detached, authorized Run and Revision objects only. It reuses the current Result, Strict, check types and validated OpenAPI snapshot. There is no database, worker, network, configuration or model call in the default path. The existing Python backend and storage requirements are sufficient.
- Matching revision IDs, a failed verdict and one correctly indexed result per check are prerequisites. Pass, unchecked and transport-error runs are ineligible. A 404 that satisfied the assertion is never diagnosed as a failed status check. The deterministic assertion layer owns verdicts.
- The response uses runId, source, observations, contractExcerpt, hypotheses and nextSteps. Each failed observation preserves its zero-based check index and typed expected/actual values, plus kind, optional approved pointer and issue. Missing differs from observed JSON null. Withheld results omit both values by returning null and retaining the reason. Only the actual status, HTTP family, documented flag, response type and approved required names enter the contract excerpt.
- Status guidance distinguishes redirects, common 4xx scenarios and server failures. Schema guidance distinguishes invalid JSON, undocumented statuses, missing schema and recorded violations. A failed missing-field assertion identifies a required property only when the selected response schema requires it. Do not infer a missing field from an omitted or redacted body. This explains recorded failures without building another parser or validator.

### Provider and disclosure contract

The provider ranks a tuple of at most 128 check indices and closed issue codes. No user or run IDs, request metadata, authorization data, body, values, raw paths, imported text or secrets cross that boundary. The deterministic mock selects the first failure of up to three distinct kinds of issue in check order. Its output is JSON such as `{"indices":[2,0]}`. Only unique integer references to failed checks are accepted. The server supplies the corresponding tentative explanations and actions from a fixed catalogue. Providers cannot supply prose, change a verdict or request tool execution.

Limit the ranking operation to one second and the returned bytes to 512. An adapter must bound reads before buffering, cooperate with cancellation and translate expected operational failures into ProviderUnavailable. Timeout, unavailable service or invalid selection preserves all observations and provides fallback advice for the first failure. Only mock selection and fallback are supported. No live provider, credential or model spending is authorized.

### Deferred integration

After B3c passes, load the run and its pinned revision under the same authorized project with a live session, project.read, results.read and diagnosis.create. Reject archived writes. Reuse saved analyses, release the transaction before ranking, then recheck access before storing or disclosing results. Retain the existing unique run constraint, concurrent winner selection and audit. Decide how older fallback rows and analysisId callers transition to the structured response before changing the route. The current Send path runs a seeded revision with zero checks. A real failed run requires the deterministic checked execution path. End-to-end evidence, RBAC races, storage and UI wiring are pending.

See the [U1.5 integration plan](diagnosis-integration.md) for authorization, persistence, cache behavior and acceptance tests after B3c verification.
