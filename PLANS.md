# Development plan

Dates are participant-provided. Target submission: 2027-01-23. Deadline: 2027-01-26.

| Dates | Stages | Exit criteria |
|---|---|---|
| Dec 26–Jan 1 | Understand, Plan, Build | Requirements reviewed, architecture and data model agreed, repository instructions, setup and working demo request |
| Jan 2–8 | Build, Test | Revised database baseline, protected bootstrap, authentication/RBAC and project management, spec import, execution, assertions and history; core tests passing |
| Jan 9–15 | Build, Test, Review | AI generation/diagnosis, run comparison, security checks, E2E demo, reviewed changes |
| Jan 16–22 | Review, Document, Ship, Automate | Defect fixes, README, evidence, release/live demo, CI and clean-clone verification |
| Jan 23 | Submit | Verify all required links and submit |
| Jan 24–25 | Contingency | Only if needed |

## Stage checklist
- [x] Understand: validate requirements, user stories, risks and acceptance criteria.
- [x] Plan: architecture, API contracts, data model, milestones and decisions.
- [ ] Build: core modules and AI integration, small reviewed increments.
- [ ] Test: unit, integration, security and end-to-end tests; record results.
- [ ] Review: review diffs/PRs with Codex, verify findings, fix or document.
- [ ] Document: README, AGENTS.md, API contracts, setup, limitations and demo.
- [ ] Ship: reproducible Docker release or live URL, tagged release, smoke test.
- [ ] Automate: CI lint/typecheck/test/build, regression checks if feasible.

## Immediate task sequence
1. Understand: review and refine docs/requirements.md. Save actual Codex VS Code evidence.
2. Plan: create docs/architecture.md (modules, entity relationships, API contracts, threat model and decisions) after requirements approval.
3. Build: scaffold minimal UI/backend/demo, establish test commands and run a first request end-to-end.
4. After B1/B2 verification, implement the revised identity/domain schema (B3b) and authentication/RBAC, project management and audit (B3c); protect all persistence-backed API access before exposing it. Apply [auth design](docs/auth-design.md) and preserve existing isolation gates. Implement the remaining MVP in vertical slices; update tests and evidence each slice.

Keep the Jan 23 target; the added auth scope increases work. Reassess milestone feasibility after verification and report blockers rather than skip security tests. Keep PROGRESS.md current. Do not mark work complete without verification.
