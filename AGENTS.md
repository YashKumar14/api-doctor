# API Doctor — agent instructions

## Required workflow
1. Read GOALS.md, PLANS.md, PROGRESS.md, and the relevant files in docs/ before changing anything.
2. Inspect the current branch, working tree, and applicable nested AGENTS.md files. Preserve unrelated changes.
3. Select only the next pending task in PROGRESS.md unless the user specifies a different one. Confirm scope and acceptance criteria; ask when a material decision is unclear.
4. Make focused changes with tests. Run applicable checks and report exact commands and results. Never claim tests ran if they did not.
5. Update PROGRESS.md and the appropriate evidence record with actual results, limitations, model/interface as displayed (or unknown), and next steps. Never fabricate transcripts or evidence.
6. Show the diff for review. The user decides when to commit, push, or merge implementation changes.

## Proposed architecture
React + TypeScript + Vite + Tailwind; Python + FastAPI + Pydantic + HTTPX; PostgreSQL + SQLAlchemy + Alembic; OpenAI API via validated structured outputs. Docker Compose and GitHub Actions. See GOALS.md and docs/requirements.md for scope.

## Repository conventions
- Planned directories: frontend/, backend/, demo-api/, docs/, evidence/, .github/workflows/.
- Use small modules, clear interfaces and typed schemas; separate request execution, assertions, AI analysis and persistence.
- Keep API contracts, migrations and test fixtures synchronized. Add regression tests for bugs.
- Exact setup, lint, test and run commands must be documented in README once implemented; do not invent commands.
- Use descriptive commit messages (feat:, test:, fix:, docs:, ci:). Preserve genuine history.
- Never auto-merge a change or publish confidential data. Use synthetic examples only.

## Engineering quality standards (required)
Aim for production-quality, maintainable engineering within the scoped local MVP. Do not claim production readiness until security, accessibility, integration and release checks are actually verified. Prefer simple, cohesive abstractions to premature frameworks.

### Frontend
- Adopt TanStack Query (`@tanstack/react-query`) for server state during frontend integration, after B1/B2 verification. Configure one QueryClient provider, typed API client, centralized query-key factory and feature-scoped query/mutation hooks. Keep UI/draft state local; do not duplicate server state in React state.
- Keep endpoint calls, runtime response validation, typed errors and serialization in a shared API layer. Use explicit cache invalidation after successful mutations and bounded/configured query retry and stale times. Never automatically retry or replay a test execution or other non-idempotent mutation; prevent double submission. Worker readiness must fail closed, not rely on stale cached readiness, and remains enforced by the backend on every execution.
- Organize feature modules around specifications, request building, cases, runs, diagnosis and comparison. Put shared primitives in components/ui/ (e.g. Button, Input, Select, Badge, Alert, Dialog, Spinner, EmptyState, Table where useful); use typed props, composition, variants, slots and children. Keep feature-specific rules in feature components or hooks. Extract repeated patterns when useful, not every trivial element.
- Use Tailwind with centralized semantic design tokens/CSS custom properties for color, spacing, typography, radii, focus and status colors. Reuse variant classes and responsive layout primitives; avoid duplicated styles, arbitrary scattered colors, unnecessary inline CSS, rigid dimensions and one-off component copies. Use configurable props/data-driven rendering for repeatable elements, not hard-coded lists of nearly identical markup.
- Provide sensible responsive layouts, meaningful semantic HTML, keyboard navigation, visible focus, accessible labels/dialogs, status announcements and adequate contrast. Include loading, empty, error, disabled, success and retry states. Render untrusted content as text, never as unsanitized HTML.
- Prefer strict TypeScript, narrow types and validated API boundaries; avoid `any`, unsafe casts, blanket suppressions or redundant effects. Separate presentation, state, API access and domain logic. Do not introduce Redux just to duplicate the query cache. Test reusable components, hooks with isolated QueryClients, error states and user-facing workflows; avoid brittle implementation-detail tests.

### Backend architecture and reuse
- Preserve the approved layered, MVC-style REST architecture: FastAPI routers are controllers, React is the presentation/view layer, domain and Pydantic/SQLAlchemy models represent the model layer; services orchestrate business logic and repositories isolate persistence. This is not classical server-rendered MVC. Refactor the B1 scaffold incrementally as B1/B2 gates and later milestones permit; avoid unnecessary folder-only churn. Use versioned routers, thin handlers, typed request/response schemas (Pydantic), dependency injection for services/config/repositories, and explicit domain boundaries. Keep parsing, execution, assertions, privacy, AI and storage independent and testable. Business rules belong in services/domain modules rather than route handlers, ORM callbacks or copy-pasted endpoints.
- Make behavior data-driven: consume validated normalized OpenAPI operations, immutable revisions and typed check definitions. Reuse bounded validation, serialization, error mapping and supported check evaluation; use explicit allowlisted registries for supported methods, fixture keys, checks and provider implementations where appropriate. Do not use arbitrary code execution, dynamic imports from user input, unrestricted destinations or generic request proxies.
- Centralize validated application settings with safe defaults, startup validation, environment-specific configuration and documented .env.example placeholders. Never hard-code credentials, deployment URLs or duplicated tunable constants. Configuration must not weaken approved size, rate, timeout, target or isolation limits; security invariants remain enforced in code. No automatic retry of non-idempotent execution or writes unless a later reviewed design provides safe idempotency.
- Use shared typed domain errors mapped to the approved HTTP Problem contract, correlation/request IDs, consistent response models and bounded pagination. Avoid blanket exception swallowing, exposing stack traces or inventing response statuses. Use appropriate async I/O, bounded concurrency, cancellation and resource cleanup; do not block the event loop with expensive work or hold database transactions open across worker/model calls.
- Keep AI providers behind small typed interfaces, with deterministic mock providers, validated structured outputs, bounded inputs and explicit fallbacks. Keep AI disabled for live calls until approved; deterministic assertions alone determine verdicts. No paid-service changes, autonomous dispatch or unrestricted tools.

### Database and persistence
- Implement the approved PostgreSQL/SQLAlchemy/Alembic design with explicit session ownership, transaction boundaries, repository methods and constraints. Reuse query logic where meaningful; enforce immutable revisions, referential integrity, atomic writes and safe concurrent updates at the database boundary. Prefer parameterized ORM statements, bounded queries, appropriate indexes and avoiding N+1 queries; inspect query plans for important paths when data warrants it.
- Use reviewed, reproducible Alembic migrations rather than application-startup schema mutations; verify fresh upgrade, applicable downgrade/re-upgrade on disposable data, persistence and rollback behavior. Never destructively migrate real data without explicit approval, backups and a recovery plan. Do not introduce speculative tables, multi-tenancy or generic CRUD abstractions without requirements.

### Security, observability and delivery
- Treat every external input (specs, headers, paths, query params, payloads, worker responses and AI output) as untrusted. Validate at boundaries, use explicit allowlists, strict types, bounded parsing and deny-by-default controls. Preserve the same-origin loopback deployment, Host/Origin checks, worker network isolation, approved synthetic targets and fail-closed Send gate. Do not loosen CORS or add arbitrary outbound execution to make development easier.
- Apply least privilege to database, containers and application processes. Keep secrets out of Git and images; redact before logging, storage, exports or model calls. Log structured, sanitized request IDs, outcomes and durations without raw sensitive content; expose only safe readiness/health information. Public/multi-user deployment, authentication, authorization and abuse controls require a separate design and verification gate, not a claim that the local MVP already provides them.
- Add deterministic pytest unit tests for domain rules, API contract/negative tests, PostgreSQL integration tests for transactions and migrations, and regression tests for security limits, malformed inputs, worker failures, concurrency and sensitive-data leakage. Run reproducible lint, type checks, test and build commands in CI; mock external AI and record actual outcomes. Review dependencies for known vulnerabilities when practical and document/fix material findings before release.
- Prefer focused, reviewable changes, clear naming, small cohesive modules, explicit interfaces and justified reuse (SOLID/DRY/KISS principles). Avoid speculative patterns, unnecessary microservices, generic frameworks or dependencies. Measure performance before optimizing; do not bypass correctness, security or approved milestone gates.

### Static analysis and SonarQube quality gates
- Adopt the Sonar way new-code quality baseline for both Python and TypeScript/React: zero new analyzer issues, review every new security hotspot, at least 80% new-code coverage and at most 3% duplicated lines on new code. These are quality targets, not measured results. Also review existing scaffold defects and test high-risk code irrespective of coverage percentages.
- Keep cognitive complexity low: prefer small cohesive functions, meaningful names, explicit types, guard clauses and reusable logic; remove dead code, unused imports, duplicated branches and unnecessary nesting. Use documented, reasoned exceptions for justified analyzer false positives rather than blanket suppressions or excluding application code to inflate metrics.
- Generate real coverage reports (Python pytest coverage XML and frontend Vitest LCOV) and use reproducible lint/typecheck/test/build checks. During Test/Review/Automate, configure SonarQube analysis for both codebases and a CI quality gate, subject to approved zero-cost tooling/hosting and access. Verify actual scanner results, review findings and resolve or document genuine exceptions before release. Never fabricate a passing gate or substitute lint results for a SonarQube scan. Do not install a scanner or server on the office laptop or incur costs without approval.
- Reference: https://docs.sonarsource.com/sonarqube-server/2025.3/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates

## Security requirements
- Public demo executes only approved synthetic targets; no unrestricted outbound requests, private/link-local/metadata destinations, unsafe redirects or remote schema references. Use network enforcement, timeouts, size/rate limits and validated destinations.
- Redact auth headers, cookies and sensitive payloads before storing/logging or sending to the model. Keep secrets outside Git; .env.example must contain placeholders.
- Treat OpenAPI specs, response bodies and AI output as untrusted. Validate generated cases and allow user review before execution.
- Assertions, not the LLM, decide pass/fail. AI findings must distinguish facts from hypotheses.
- Mock model calls in CI; no live API keys required for automated tests.

## Definition of done
Acceptance criteria and engineering quality standards met, relevant tests pass (or blockers explicitly reported), SonarQube quality gate verified when configured (otherwise explicitly pending; no claimed compliance), diff reviewed, docs/progress/evidence updated, no secrets or confidential material. All eight challenge stages must be documented based on actual work.
