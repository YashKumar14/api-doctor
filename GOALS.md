# API Doctor — goals

## Challenge
Build with Codex One-Month Challenge. Workshop: December 26, 2026. Target submission: January 23, 2027. Participant-provided deadline: January 26, 2027; exact cutoff unverified. Target all work complete January 22.

## Problem
Developers lose time manually constructing API tests, diagnosing unexpected responses, and identifying regressions. API Doctor combines deterministic API testing with AI-assisted test generation and evidence-based debugging.

## MVP
- Secure local multi-user login with JWT access and rotating opaque refresh sessions, database-backed RBAC, project membership and audit; one global Admin, administrator provisioning, multi-project creation/archival and scoped assignments; one seeded sample project.
- Build and execute REST requests against an approved synthetic demo API; display status, response and latency.
- Import OpenAPI JSON/YAML, identify endpoints, validate response schemas.
- Generate editable positive, negative and boundary tests from endpoint specifications.
- Evaluate deterministic status, schema, field and latency assertions; save history.
- Explain failures with sanitized observed evidence, distinguish hypotheses and suggest next debugging steps.
- Compare runs for regressions and export results.
- Deliver a reproducible demo with passing and failing examples.

## Proposed stack
React, TypeScript, Vite, Tailwind, TanStack Query (planned after B1/B2 verification); FastAPI, Pydantic, HTTPX; PostgreSQL, SQLAlchemy, Alembic; OpenAI API; pytest, Vitest, React Testing Library, Playwright; Docker Compose and GitHub Actions. Model and deployment hosting remain open decisions. Begin with direct OpenAPI spec lookup; vector retrieval, function calling, MCP and agent orchestration are stretch features, not MVP dependencies.

## Success criteria
A clean clone can be run using documented instructions, import a demo spec, generate/edit a test, run deterministic assertions, inspect a failure diagnosis and compare results. Core workflows, authentication, authorization and cross-project denial covered by automated tests and CI. No uncontrolled outbound execution or secret leakage. Release/live demo and evidence pack satisfy all eight stages.

## Out of scope
Load testing, enterprise multi-tenancy, arbitrary public API proxying, autonomous production changes, and employer/customer data.
