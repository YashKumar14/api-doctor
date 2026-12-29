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

## Security requirements
- Public demo executes only approved synthetic targets; no unrestricted outbound requests, private/link-local/metadata destinations, unsafe redirects or remote schema references. Use network enforcement, timeouts, size/rate limits and validated destinations.
- Redact auth headers, cookies and sensitive payloads before storing/logging or sending to the model. Keep secrets outside Git; .env.example must contain placeholders.
- Treat OpenAPI specs, response bodies and AI output as untrusted. Validate generated cases and allow user review before execution.
- Assertions, not the LLM, decide pass/fail. AI findings must distinguish facts from hypotheses.
- Mock model calls in CI; no live API keys required for automated tests.

## Definition of done
Acceptance criteria met, relevant tests pass (or blockers explicitly reported), diff reviewed, docs/progress/evidence updated, no secrets or confidential material. All eight challenge stages must be documented based on actual work.
