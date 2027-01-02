# Development progress

Last updated: 2027-01-02 (IST date). Target submission: 2027-01-23.

## Verified setup
- [x] Public GitHub repository created with initial README and MIT license.
- [x] GitHub account/repository access verified for ChatGPT.
- [x] Participant reported local VS Code cloning and Codex extension setup complete.
- [x] Shared project instructions, goals, plan, requirements draft and evidence index initialized in this change.

## Current stage: Build
- [ ] AD-B3C-SONAR-CLOUD-002 — Participant confirmed Cloud OSS binding and secret setup. [Workflow and mapping checks](evidence/08-automate.md#ad-b3c-sonar-cloud-002) prepared locally. Verify repository variables, main baseline, PR analysis, imports and gate after approval. Hold PR #1 and V10.1.
- [ ] AD-B3C-SONAR-002-R1 — [Cloud OSS integration plan and evidence](evidence/08-automate.md#ad-b3c-sonar-002-r1). Await participant confirmation of public project binding, OSS plan, region, keys and secret readiness before implementing. Local Community Build remains optional. No Cloud gate verified. Keep PR #1 draft.
- [ ] AD-B3C-SONAR-001 — [Preflight and tests](evidence/04-test.md#ad-b3c-sonar-001) on ae09d91 with proposed local verification changes. [Pinned configuration](docs/sonarqube-local.md) validated offline. Docker VM map limit below requirement and little free host memory. No scan, gate or participant acceptance. [Review](evidence/05-review.md#ad-b3c-sonar-001) pending compatible host and final-head checks. Hold PR #1 and V10.1.
- [ ] AD-B3C-VER-002 — [Personal verification](evidence/04-test.md#ad-b3c-ver-002) on f3cf9b4 plus local test changes passed backend, storage, frontend, Chrome and worker checks. [Review](evidence/05-review.md#ad-b3c-ver-002) records the unchanged V10 reference, unresolved risks and pending participant acceptance, SonarQube and final commit verification. Keep PR #1 draft and V10.1 on hold.
- [x] AD-V10-PLAN-001 — [V10 gap analysis and phased plan](docs/v10-plan.md), [static evidence](evidence/02-plan.md#ad-v10-plan-001). Planning only. Keep B3c acceptance first. V10.1 extends the existing Query integration after verified B3c integration. B4 remains separate.
- [x] U1 — Reviewed MVP stories, risks, acceptance checks and proposed defaults. See [Understand evidence](evidence/01-understand.md).
- [x] U2 — Participant approved all six MVP defaults. See [approved requirements](docs/requirements.md) and [approval evidence](evidence/01-understand.md).
- [x] P1 — Drafted [architecture](docs/architecture.md) and [Plan evidence](evidence/02-plan.md) for review.
- [x] P2 — Participant approved the architecture with isolation and latency conditions. See [Plan evidence](evidence/02-plan.md) and [architecture](docs/architecture.md).
- [x] B1 — Docker Desktop on Windows verified. Both workers passed isolation and restart checks. Locked POST returned 503 and the verified fixture returned 200.
- [x] B2 — All 47 offline parser tests passed, including B1 regressions in the full suite.
- [x] B3a — [Database design](docs/database-design.md) completed, statically reviewed and participant approved, including separate safely comparable observation changes. No migrations, database access or runtime verification. See [Build evidence](evidence/03-build.md#b3a-database-design).
- [x] B3a-auth — Participant approved [authentication/RBAC and audit design](docs/auth-design.md) extending the local MVP before B3b. Nine additional identity/session/permission/audit tables, protected admin bootstrap and project authorization policy; documentation only, no code, database or tests. See [Build evidence](evidence/03-build.md#b3a-auth-extension--2026-12-30-ist).
- [x] Personal laptop verification — [B1 and B2 results](evidence/03-build.md#personal-laptop-verification). Participant reviewed the results before B3b.
- [x] B3b — Implemented and verified [internal PostgreSQL storage](docs/storage.md), 17 tables, protected bootstrap, scoped permissions, history and comparisons. [Verification evidence](evidence/03-build.md#b3b-storage-verification). Approved before B3c.
- [ ] B3c — Local authentication, dynamic RBAC, management UI and authorized persistence implemented. [Verification and limitations](evidence/03-build.md#b3c-verification). [Final review](evidence/05-review.md) in progress. Updated head requires fresh verification before merge.
  - [AD-B3C-VER-001](evidence/04-test.md#ad-b3c-ver-001) at 7f06a1c passed hosted quality, Windows storage, browser and worker verification. Acceptance stack started. Keep PR #1 in draft pending local SonarQube, manual acceptance, remaining readiness review and verification of any new head.
- [ ] Frontend integration — After B1/B2 verification, adopt TanStack Query with typed API layer, QueryClient, key factory, feature hooks, explicit invalidation and no automatic retries of non-idempotent mutations. Extract reusable UI primitives and semantic CSS tokens, component variants, responsive layouts and accessible loading/empty/error states; add component and workflow regression tests. Preserve the fail-closed execution gate. Apply the engineering standards in AGENTS.md to all remaining work. Complete in small increments alongside relevant backend features.
- [ ] Remaining MVP implementation, testing, review, documentation, shipping and automation.
- [ ] Code quality / SonarQube — Apply the layered MVC-style separation and Sonar way new-code targets in AGENTS.md incrementally. Add genuine backend/frontend coverage reports and configure a SonarQube CI quality gate during Test/Review/Automate, subject to approved no-cost tools and access; record actual scan findings and gate status. No scan performed yet.

## Evidence and verification
Initial setup was ChatGPT-assisted. U1 records the Codex review separately. U2 and P2 record participant approval through ChatGPT; P1 records Codex architecture work. See [Build evidence](evidence/03-build.md) for the verification runs. Send requires current worker verification on every deployment.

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

2026-12-31 | B1/B2 | Fixed Desktop loopback publication and verifier, added gate regressions | Docker smoke test, pytest, Ruff, TypeScript, Vitest and build passed | [Evidence](evidence/03-build.md#personal-laptop-verification) | Review before B3b

2026-12-31 | B3b | SQLAlchemy, Alembic, Unix peer access and internal services | 71 host tests, PostgreSQL integration and lifecycle, lint, types, 2 UI tests and build passed | [Build evidence](evidence/03-build.md#b3b-storage-verification) | Participant review before commit. B3c not started. SonarQube pending.

2026-12-31 | B3c final review | Added maintenance, authorization and session fixes, test cases and quality configuration | Static checks only, [fresh verification pending](evidence/04-test.md) | [Review](evidence/05-review.md) | Hold merge and next milestone until all gates pass

2026-12-31 | B3c pre-merge follow-up | Management guards, built-in role protection, credential race tests and CI pins | [Review](evidence/05-review.md), [hosted baseline](evidence/08-automate.md) | Keep PR 1 in draft pending [personal verification](evidence/04-test.md). No B4.

2026-12-31 | B3c hosted checks | [Pinned CI passed on 2fa13b9](https://github.com/YashKumar14/api-doctor/actions/runs/52932511034), 126 Python and 10 UI tests | Added focused HTTP auth regressions for the next CI run | [PR 1](https://github.com/YashKumar14/api-doctor/pull/1) remains draft pending personal verification

2026-12-31 | B3c configuration | Centralized validated limits, Compose forwarding and access-aware browser refresh | [Initial hosted run](https://github.com/YashKumar14/api-doctor/actions/runs/52955085797) passed 160 pytest and 12 Vitest tests | [Evidence](evidence/03-build.md#b3c-runtime-configuration--2026-12-31-ist) | Keep PR 1 draft pending final hosted and personal-laptop checks

2026-12-31 | B3c AD-B3C-AUD-001 | [Production review](docs/production-readiness.md) from 3d12e07, credential cache, audit paging, correlated HTTP errors, build constraints and API liveness | [Hosted 847c34b](https://github.com/YashKumar14/api-doctor/actions/runs/52964381701) passed 164 pytest and 14 Vitest | [Personal verification](evidence/04-test.md) and Sonar pending. Keep PR 1 draft and B4 separate.
