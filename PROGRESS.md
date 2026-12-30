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
- [ ] **B2 — Next task (independent of Docker):** Implement the bounded, offline OpenAPI 3.0.x JSON/YAML contract parser and operation normalization in `backend/contracts`, using synthetic GET/POST fixtures and the approved requirements/architecture. Support only the approved schema subset and acyclic local `components/schemas` references; reject unsupported/malformed contracts atomically, including duplicate keys, YAML aliases/tags, excessive depth/size/expansion, recursive/remote references and unsafe input. Never fetch external references or trust imported server URLs. Map only registry-matching operations to executable identities; keep others view-only. Add pure pytest tests for equivalent JSON/YAML, local references and all rejection limits. If exposing import/list routes, use the existing in-memory repository and preserve B1's closed execution gate; no live AI or actual request dispatch. Run available unit tests/lint and regressions, update `evidence/03-build.md` and this tracker with actual outcomes, and present the diff for review. Do not require Docker, PostgreSQL or the participant's personal laptop to complete the offline parser tests.
- [ ] B3 — PostgreSQL/SQLAlchemy models, Alembic baseline, persistence and integration verification after B1 Docker checks are available.
- [ ] Remaining MVP implementation, testing, review, documentation, shipping and automation.

## Evidence and verification
Initial setup was ChatGPT-assisted. U1 records the Codex review separately. U2 and P2 record participant approval through ChatGPT; P1 records Codex architecture work. B1 local test results and runtime blockers are in [Build evidence](evidence/03-build.md). B2 may proceed independently while B1 is deferred; no isolation checks may be skipped and no real execution may be enabled until B1 passes.

## Work log format
Date | Task | Change | Verification | Evidence/commit/PR links | Next step/blockers

2026-12-29 | U1 | Refined requirements and documented trade-offs | Manual scope review and git diff --check | [Evidence](evidence/01-understand.md) | U2 participant approval before P1

2026-12-29 | U2 | Participant approved six MVP defaults via ChatGPT | Approval recorded in requirements and Understand evidence | [Evidence](evidence/01-understand.md) | P1 architecture review before implementation

2026-12-29 | P1 | Architecture and typed contracts drafted | Documentation checks and manual review | [Evidence](evidence/02-plan.md) | Participant review before B1

2026-12-30 | P2 | Architecture approved with B1 isolation and latency requirements | Architecture matched reviewed commit; documentation approval only | [Evidence](evidence/02-plan.md) | B1 scaffold and verify runtime gates

2026-12-30 | B1 | Scaffold and verification script | 8 pytest and 2 Vitest passed, build and lint passed | [Evidence](evidence/03-build.md) | Docker Desktop unavailable, Send locked

2026-12-30 | B1/B2 sequencing | Participant authorized independent work while personal laptop is unavailable until approximately 21:00 IST | Documentation coordination only, no tests run | [Progress](PROGRESS.md) | B2 offline contract parser; B1 verification remains pending
