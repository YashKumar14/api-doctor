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

### Backend, database and delivery
- Keep route handlers thin; use typed service/repository contracts, explicit validation, domain error mapping and transaction boundaries. Separate config, storage, execution, assertions and AI. Never hide errors or treat failed checks as success.
- Use reviewed migrations, deterministic fixtures, database constraints, safe parameterized access and indexes informed by queries. Keep credentials out of code, logging and test artifacts; use scoped permissions and fail-closed defaults.
- Use consistent naming, structured safe logging, meaningful error handling, small reviewable diffs, locked/reproducible dependencies, documented commands and automated lint/typecheck/build/unit/integration checks. Include regression tests and update documentation and evidence with actual results. Follow least privilege, no unapproved paid services, and existing isolation gates.
- Avoid overengineering (unnecessary microservices, global state, generic abstractions or dependencies); choose maintainable solutions justified by current requirements. Deployment beyond the local MVP requires separate review.

## Security requirements
- Public demo executes only approved synthetic targets; no unrestricted outbound requests, private/link-local/metadata destinations, unsafe redirects or remote schema references. Use network enforcement, timeouts, size/rate limits and validated destinations.
- Redact auth headers, cookies and sensitive payloads before storing/logging or sending to the model. Keep secrets outside Git; .env.example must contain placeholders.
- Treat OpenAPI specs, response bodies and AI output as untrusted. Validate generated cases and allow user review before execution.
- Assertions, not the LLM, decide pass/fail. AI findings must distinguish facts from hypotheses.
- Mock model calls in CI; no live API keys required for automated tests.

## Definition of done
Acceptance criteria and engineering quality standards met, relevant tests pass (or blockers explicitly reported), diff reviewed, docs/progress/evidence updated, no secrets or confidential material. All eight challenge stages must be documented based on actual work.
