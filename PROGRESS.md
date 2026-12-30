# Development progress

Last updated: 2026-12-30 (IST date). Target submission: 2027-01-23.

## Verified setup
- [x] Public GitHub repository created with initial README and MIT license.
- [x] GitHub account/repository access verified for ChatGPT.
- [x] Participant reported local VS Code cloning and Codex extension setup complete.
- [x] Shared project instructions, goals, plan, requirements draft and evidence index initialized in this change.

## Current stage: Build
- [x] U1 — Reviewed MVP stories, risks, acceptance checks and proposed defaults. See [Understand evidence](evidence/01-understand.md).
- [x] U2 — Participant approved all six MVP defaults. See [approved requirements](docs/requirements.md) and [approval evidence](evidence/01-understand.md).
- [x] P1 — Drafted [architecture](docs/architecture.md) and [Plan evidence](evidence/02-plan.md) for review.
- [x] P2 — Participant approved the architecture with isolation and latency conditions. See [Plan evidence](evidence/02-plan.md) and [architecture](docs/architecture.md).
- [ ] B1 — Scaffold implemented; Windows Docker verification deferred until the participant has access to the personal laptop (approximately 21:00 IST). Pending, not complete: Scaffold React/TypeScript/Vite/Tailwind, FastAPI and the synthetic fixture worker per the approved architecture. Configure Docker Compose and a seeded in-memory operation; establish documented development/test commands and a single end-to-end synthetic request. Before enabling Send, verify on Docker Desktop for Windows the socket permissions, denied IPv4/IPv6 sockets and recovery from a killed worker; fail closed if compatibility or isolation is unverified. No TCP fallback. Clearly label the latency as local fixture execution plus IPC (not external network latency). Run available tests, document exact outcomes/blockers, update this tracker and `evidence/03-build.md` plus the evidence index, and present changes for review. Keep live AI disabled and hosting deferred; leave PostgreSQL persistence for the next milestone.
- [ ] B2 — Implemented, verification pending. Offline OpenAPI 3.0.x JSON/YAML parser, immutable operations, local schema references, limits and synthetic tests added. Static review only. Participant deferred dependency installation, pytest (including B1 regressions) and lint until personal laptop access. See [Build evidence](evidence/03-build.md#b2-offline-contract-parser). Keep Send locked and B1 pending.
- [x] B3a — [Database design](docs/database-design.md) completed, statically reviewed and participant approved, including separate safely comparable observation changes. No migrations, database access or runtime verification. See [Build evidence](evidence/03-build.md#b3a-database-design).
- [x] B3a-auth — Participant approved [authentication/RBAC and audit design](docs/auth-design.md) extending the local MVP before B3b. Nine additional identity/session/permission/audit tables, protected admin bootstrap and project authorization policy; documentation only, no code, database or tests. See [Build evidence](evidence/03-build.md#b3a-auth-extension--2026-12-30-ist).
- [ ] **Next task — Personal laptop verification:** Finish B1 Docker worker isolation verification and B2 runtime tests, lint and B1 regressions per README/evidence. Record exact results and blockers; do not unlock Send until B1 succeeds. Keep office laptop free of project dependency installations and runtime tests.
- [ ] B3b — Implement PostgreSQL/SQLAlchemy models, Alembic baseline, persistence and integration verification per approved database and auth designs (including identity tables, multi-project schema, membership, actor FK attribution, secure bootstrap, scoped queries and grants) only after B1/B2 runtime checks pass. Do not expose persistence-backed domain endpoints before B3c authorization guards pass. Include separate `changedObservations` indices for comparable sanitized values, alongside `changedChecks`, and test withheld/unevaluated observations, missing versus null, and unchanged pass/fail with changed observed values.
- [ ] B3c — Implement and verify authentication, signed JWT access, rotating opaque refresh sessions, local admin provisioning, dynamic scoped RBAC, project membership, audit, API authorization and reusable frontend login/admin integration per [auth design](docs/auth-design.md). Include single global Admin (no separate system/project-admin roles), admin-only in-app user/role/permission/project management, archive/restore and scoped assignment management, reserved administrator safeguards and direct API denial tests for all other roles. Test revoked/invalid tokens, replay, roles, cross-project access, secrets and failure paths; public hosting remains deferred.
- [ ] Frontend integration — After B1/B2 verification, adopt TanStack Query with typed API layer, QueryClient, key factory, feature hooks, explicit invalidation and no automatic retries of non-idempotent mutations. Extract reusable UI primitives and semantic CSS tokens, component variants, responsive layouts and accessible loading/empty/error states; add component and workflow regression tests. Preserve the fail-closed execution gate. Apply the engineering standards in AGENTS.md to all remaining work. Complete in small increments alongside relevant backend features.
- [ ] Remaining MVP implementation, testing, review, documentation, shipping and automation.
- [ ] Code quality / SonarQube — Apply the layered MVC-style separation and Sonar way new-code targets in AGENTS.md incrementally. Add genuine backend/frontend coverage reports and configure a SonarQube CI quality gate during Test/Review/Automate, subject to approved no-cost tools and access; record actual scan findings and gate status. No scan performed yet.

## Evidence and verification
Initial setup was ChatGPT-assisted. U1 records the Codex review separately. U2 and P2 record participant approval through ChatGPT; P1 records Codex architecture work. B1 local test results and runtime blockers are in [Build evidence](evidence/03-build.md). B2 and B3a design may proceed independently while B1 is deferred; no isolation checks may be skipped and no real execution may be enabled until B1 passes.

## Work log format
Date | Task | Change | Verification | Evidence/commit/PR links | Next step/blockers

2026-12-29 | U1 | Refined requirements and documented trade-offs | Manual scope review and git diff --check | [Evidence](evidence/01-understand.md) | U2 participant approval before P1

2026-12-29 | U2 | Participant approved six MVP defaults via ChatGPT | Approval recorded in requirements and Understand evidence | [Evidence](evidence/01-understand.md) | P1 architecture review before implementation

2026-12-29 | P1 | Architecture and typed contracts drafted | Documentation checks and manual review | [Evidence](evidence/02-plan.md) | Participant review before B1

2026-12-30 | P2 | Architecture approved with B1 isolation and latency requirements | Architecture matched reviewed commit; documentation approval only | [Evidence](evidence/02-plan.md) | B1 scaffold and verify runtime gates

2026-12-30 | B1 | Scaffold and verification script | 8 pytest and 2 Vitest passed, build and lint passed | [Evidence](evidence/03-build.md) | Docker Desktop unavailable, Send locked

2026-12-30 | B1/B2 sequencing | Participant authorized independent work while personal laptop is unavailable until approximately 21:00 IST | Documentation coordination only, no tests run | [Progress](PROGRESS.md) | B2 offline contract parser; B1 verification remains pending

2026-12-30 | B2 | Offline parser and contract validation prepared for review | Static syntax and whitespace checks only, runtime tests and lint pending | [Evidence](evidence/03-build.md#b2-offline-contract-parser) | Verify on personal laptop, retain independent B1 isolation gates

2026-12-30 | B3a sequencing | Participant approved independent database design while awaiting personal laptop | Coordination only, no code or tests run | [Progress](PROGRESS.md) | B3a design review; B1/B2 runtime and B3b integration still pending

2026-12-30 | B3a | Proposed PostgreSQL schema, transactions, cutover and verification plan | Static review only | [Design](docs/database-design.md) and [evidence](evidence/03-build.md#b3a-database-design) | Participant review and B1/B2 verification before B3b

2026-12-30 | B3a approval | Participant approved database design; clarified comparisons for safe observations | Documentation review only, no runtime tests | [Design](docs/database-design.md) and [evidence](evidence/03-build.md#b3a-participant-approval--2026-12-30-ist) | B1/B2 verification before B3b

2026-12-30 | Engineering standards | Participant approved TanStack Query and reusable, production-quality frontend and project conventions | Documentation coordination only, no dependencies installed or tests run | [AGENTS.md](AGENTS.md) | Implement after B1/B2 verification

2026-12-30 | Backend engineering standards | Participant requested reusable, data-driven and secure backend engineering; expanded required architecture, database, security and test standards in AGENTS.md | Documentation only; no dependencies installed, source code changed or tests run | [AGENTS.md](AGENTS.md) | Apply in all remaining slices, preserving B1/B2 verification and B3b gates

2026-12-30 | MVC and SonarQube standards | Clarified layered REST/MVC-style architecture and recorded Sonar way new-code quality targets at participant request | Static source inspection only; no scan, installs or runtime tests | [AGENTS.md](AGENTS.md) | Incremental refactoring and quality gate verification in remaining milestones; retain current B1/B2 verification gates

2026-12-30 | B3a-auth | Participant approved extending local MVP with JWT, dynamic RBAC, project membership and audit before B3b | Design and documentation only; no migration, dependencies, source code or runtime tests | [Auth design](docs/auth-design.md), [Build evidence](evidence/03-build.md#b3a-auth-extension--2026-12-30-ist) | B1/B2 verification, then B3b schema and B3c auth; target Jan 23 unchanged, reassess workload

2026-12-30 | B3a-auth refinement | Participant requires only system administrators to add/manage users, roles, permissions and assignments through the application; project admins cannot grant identity privileges | Documentation only, no implementation or runtime tests | [Auth design](docs/auth-design.md) | Implement and verify admin UI plus backend gates in B3c

2026-12-30 | B3a project/RBAC revision | Participant approved a single global Admin, multiple local projects and Admin-only project/identity management; Developer/Tester/Viewer/custom roles scoped to project membership | Updated design only, no schema or runtime tests | [Auth design](docs/auth-design.md), [Database design](docs/database-design.md) | Implement B3b revised tables and B3c project/auth UI/API after B1/B2 verification; target Jan 23 unchanged, added scope increases risk
