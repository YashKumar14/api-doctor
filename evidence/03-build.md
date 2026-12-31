# Build — B1, B2 and B3b verification

2026-12-30 IST. Codex with IDE workspace context and PowerShell. Exact displayed model and IDE host unknown. Started at clean main 5ef6a68. Prompt: “Read AGENTS.md and complete the next pending task in PROGRESS.md.”

Read repository guidance and approved P2 gates. Used terminal editing, dependency installation, local tests and static review. Added React/TypeScript/Vite/Tailwind UI, FastAPI in-memory seed and runs, bounded IPC, isolated fixture worker design, Docker Compose and Windows verification script. See [setup](../README.md). No new participant approval, commit, PR or CI result.

## Local results

- Initial sandbox blocked ensurepip, npm cache access, esbuild spawning and pytest temporary directories. Retried with approved permissions. npm initially failed with edgesOut. npm.cmd --prefix frontend install --legacy-peer-deps --no-audit --no-fund --save-dev @testing-library/dom@10 succeeded. Python setup used python -m venv .venv and .venv\Scripts\python -m pip install -q -r requirements-dev.txt --retries 1.
- npm.cmd --prefix frontend run lint passed. npm.cmd --prefix frontend run build passed (29 modules). npm.cmd --prefix frontend test passed 2 tests with simulated API responses.
- .venv\Scripts\ruff check backend demo-api tests passed after fixes. .venv\Scripts\python -m compileall -q backend demo-api tests emitted no errors.
- .venv\Scripts\python -m pytest -q passed 8 tests. Starlette warned about HTTPX TestClient deprecation. Tests include real in-process fixture invocation with simulated IPC, closed gate, worker ID change, transport failure, capacity, framing, request rejection and static Compose YAML checks.
- PowerShell Parser.ParseFile on verify.ps1 returned zero syntax errors. docker version and docker compose config failed because docker was not found. No Docker Desktop installation found in usual locations. No image build, real socket permissions, seccomp denial, worker recovery, browser smoke test or full end-to-end run verified. No live AI calls.

Next: verify on Docker Desktop for Windows using the README sequence, record the real results and review the diff before closing B1. Send remains locked without verification.

## B2 offline contract parser

2026-12-30 IST. Codex workspace with Bash, exact displayed model unknown. Started on clean main at 6ea83c8. Participant requested B2 independently of B1 and subsequently deferred installation and runtime tests until personal laptop access. Used local file editing, static code review and syntax inspection.

- Added backend/contracts and synthetic pytest cases. Moved PyYAML from development to backend requirements and included the package in the API image definition. No import routes, model calls, persistence or worker changes.
- Reviewed the fixture mapping against backend/api.py, backend/execution.py and demo-api/fixture.py. Reviewed depth, cached expansion accounting and rejection paths. Added JSON depth screening before decoding and improved malformed-input fixtures to exercise rejection inside valid documents.
- Before deferral, `python3 -m venv .venv` failed because ensurepip was unavailable. The system lacked pip. The bootstrap download failed DNS resolution and the permission retry was declined. No dependencies installed. A partial ignored .venv may remain locally.
- Static only. `python3 -m ast FILE >/dev/null` exited 0 for each of backend/contracts/loader.py, backend/contracts/schema.py, backend/contracts/__init__.py and tests/test_contracts.py. `git diff --check` and whitespace inspection of new files found no issues. No imports or tests were executed by these checks.
- Pending on the personal laptop, from the repository root in PowerShell after Python environment setup per README

~~~powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q tests/test_contracts.py
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check backend demo-api tests
~~~

All B2 tests, B1 regression tests and lint remain unexecuted in this session. No image build or Docker checks. B1 still requires Windows socket permissions, IPv4/IPv6 denial and killed-worker recovery before Send can be enabled. Record actual results before closing either task. No commit, push or PR.

## B3a database design

2026-12-30 IST. Codex workspace with Bash, exact displayed model unknown. Started on clean main at 511d896. Participant requested design only and deferred B1 and B2 runtime verification.

Read project guidance, requirements, architecture and current B1/B2 source. Drafted the [database design](../docs/database-design.md) and cross-checked the seed UUID, item1 registry mapping, worker gate, timing, run fields and comparison contract. Proposed snapshot limits, comparison details and cutover trade-offs await participant review.

Static checks only. `git diff --check` produced no diagnostics. `git diff --no-index --check /dev/null docs/database-design.md` produced no whitespace diagnostics (exit 1 for the new file). Checked relative design links locally with `test -f`. No dependencies installed, network requests, Docker, database access, migration implementation, live AI or runtime tests. All integration scenarios remain pending. B3b waits for participant review and B1/B2 runtime verification. No commit or push.

## B3a participant approval — 2026-12-30 IST

Participant approved the database design in ChatGPT. The B3a draft was committed in [e2ff721](https://github.com/YashKumar14/api-doctor/commit/e2ff7218d56801fe6dcb9b56e8457a095089e23e). Approved the proposed storage limit, gradually expanded fixture coverage, immutable revision comparisons, temporary B1 history cutover and no automatic redispatch. Added the reviewed refinement: compare safely disclosed observed values separately from pass/fail changes, excluding withheld or unevaluated evidence. This record is documentation coordination, not another Codex IDE session. No dependencies installed, migrations run, or runtime tests executed. B1 and B2 verification must pass before B3b.

## B3a-auth extension — 2026-12-30 IST

Participant asked whether user/role tables and JWT are needed, then approved extending the local MVP before B3b. ChatGPT inspected the current GitHub schema, backend API, requirements and architecture and drafted [auth/RBAC design](../docs/auth-design.md), cross-linked the amended plans and recorded the decision. Design includes nine additional identity/session/RBAC/audit tables, scoped memberships, JWT access and digest-only rotating refresh tokens, protected bootstrap without a default password, security acceptance tests and explicit local-only scope. No additional Codex VS Code session, dependencies, implementation, database access, migrations, live AI or runtime tests. B1/B2 checks still gate B3b; authenticated API exposure gates on B3c. No public hosting or paid service authorized; target Jan 23 remains unchanged pending feasibility review.

## B3a project and RBAC revision — 2026-12-30 IST

Participant approved exclusive Admin management of users, roles, permissions and projects, and requested replacing separate system/project administrator roles with one global Admin. ChatGPT revised the existing [auth design](../docs/auth-design.md), [database design](../docs/database-design.md), requirements, architecture and project instructions. Retain the existing 17 proposed tables, make project slugs unique rather than fixed, support project creation/metadata/archive/restore, scope non-admin access and cross-project tests, and keep admin management reserved. One sample seed remains; no public hosting, new destinations or extra execution capacity. Documentation only, no Codex IDE session, source changes, migrations, dependency installs or runtime tests. B1/B2 verification still gates B3b/B3c.

## Personal laptop verification

2026-12-31 IST. Codex IDE context and PowerShell, exact displayed model unknown. Clean main at 9e25fe7. Participant requested B1 Docker isolation and B2 runtime checks, fixes, evidence and review before committing. No B3b work, credentials, hosting or live AI. This entry supersedes earlier pending status.

### Docker Desktop

- Initial docker version found no running engine. docker desktop start and docker version confirmed Desktop 4.103.0, Linux Engine 29.10.2. docker compose config --quiet and docker compose up --build -d succeeded.
- First .\verify.ps1 stopped because the OS environment variable was absent. docker compose ps and docker inspect api-doctor-api-1 --format '{{json .HostConfig.PortBindings}} {{json .NetworkSettings.Ports}}' showed a requested loopback binding but an empty effective mapping. The loopback GET was refused. docker compose exec -T api python execution.py returned two distinct boot IDs.
- Used PowerShell 7 platform detection and checked the local Docker Desktop named pipe. Changed only the API network to a dedicated bridge. API process prebinds its listener, then applies the shared seccomp policy and tests denied IPv4/IPv6 creation before serving. The restriction is process-level. Workers still use network_mode none, unique socket volumes and no TCP fallback.
- docker compose down, docker compose config --quiet and docker compose up --build -d recreated the network. docker compose ps showed 127.0.0.1:8000->8000/tcp only. Final .\verify.ps1 passed. Before verification, POST returned 503 isolation_unverified. Both workers ran as UID 10001, socket mode 0600, denied IPv4 and IPv6 creation with EPERM and returned fresh boot IDs after individual SIGKILL and explicit Compose starts.
- Final seeded run c144547b-1320-4f72-a1f0-c4f4fe73ad6f returned fixture HTTP 200, {"id":1,"quantity":2}, unchecked, 2.72917 ms local fixture plus IPC. No external latency claim. Stack left running. HTTP smoke test and component tests only, no browser automation.

### Local checks

Python 3.13.17 and Node 24.6.0. Commands from repository root.

- .venv\Scripts\python -m pip install -r requirements-dev.txt found requirements satisfied. .venv\Scripts\python -m pip check found no broken requirements.
- .venv\Scripts\ruff check --fix tests/test_contracts.py corrected one import grouping issue. .venv\Scripts\ruff check backend demo-api tests passed.
- .venv\Scripts\python -m pytest -q tests/test_contracts.py passed 47. .venv\Scripts\python -m pytest -q passed 61 including six added socket metadata, identity and framing regressions. One Starlette HTTPX TestClient deprecation warning remains.
- npm.cmd --prefix frontend ci --legacy-peer-deps installed 198 packages, audit reported zero vulnerabilities. npm.cmd --prefix frontend run lint passed TypeScript checks. npm.cmd --prefix frontend test passed 2. npm.cmd --prefix frontend run build passed with 29 modules.
- git diff --check passed with Windows line ending warnings. Review pending, no commit or PR.

### Local coverage only

~~~powershell
$env:COVERAGE_FILE='.venv/.coverage'
.venv\Scripts\python -m pip install -q pytest-cov
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=xml:.venv/coverage.xml --cov-report=term
npm.cmd --prefix frontend install --no-save --package-lock=false --legacy-peer-deps @vitest/coverage-v8@4.1.12
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
~~~

Python measured 459/561 statements (82% rounded). Windows pytest does not instrument Linux container processes. Vitest reported App.tsx only, 20/23 lines and 20/27 statements. XML and LCOV are local ignored artifacts. SonarQube new-code gate and scan remain pending. Next step is participant review before B3b.

## B3b storage verification

2026-12-31 IST. Codex with IDE context and PowerShell 7. Exact displayed model unknown. Clean main at 41e6c2d. Participant reviewed B1/B2 and requested B3b PostgreSQL persistence, protected bootstrap and tests, keeping B3c and HTTP cutover deferred. Used workspace editing, local terminal, Windows Python 3.13, Node 24 and Docker Desktop Linux containers. No external publication, real account, paid service or commit.

### Implementation and fixes

- Added [optional Compose storage](../compose.storage.yaml), isolated PostgreSQL 17 with peer-only socket access, distinct migration/bootstrap/application UIDs, SQLAlchemy Core models, frozen Alembic revision 0001, async repositories and service transactions. See [storage notes](../docs/storage.md). The optional API preflight connects after IP socket creation is denied. B1 HTTP state remains ephemeral.
- The first migration bound UUID seed IDs as strings. PostgreSQL rejected the insert and the public table count was zero after rollback. Corrected the bound type. Fixed offline imports relative to alembic.ini. A shared Python mapping made the YAML test emit forbidden aliases. Copied the mapping in the test without relaxing the parser.
- Added typed synthetic projections, actor attribution, project role mapping and membership checks, history pagination, comparison and export. Timing now rounds nanoseconds up to integer microseconds before wire conversion. No JWT/session or administration endpoints.
- Early probes used an isolated doctor_b3b_1231 Compose project. Removed that project and its new volumes after testing. Final verification used another randomly named project. docker compose ps confirmed the original three demo containers were still running.

### Commands and outcomes

~~~powershell
.venv\Scripts\python -m pip install -q -r requirements-dev.txt
.venv\Scripts\python -m pip check
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\ruff format --check backend/storage backend/migrations tests/storage tests/test_storage.py
.venv\Scripts\python -m mypy --platform linux --strict --follow-imports=silent backend/storage
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql
.\tests\storage\verify.ps1
.venv\Scripts\python -m pytest -q
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
git diff --check
~~~

- Dependency check, Ruff, formatting and mypy passed. Strict checking covers 11 storage files on the deployment platform. Offline DDL included 17 application tables and Alembic bookkeeping. Working tree checks produced Windows line-ending warnings.
- [Lifecycle script](../tests/storage/verify.ps1) passed. Alembic check found no drift. Fresh upgrade created 17 tables, four roles, 15 permission definitions and zero accounts. The expected pre-bootstrap readiness refusal occurred. Simultaneous synthetic bootstrap created one Admin and the pinned fixture. A second bootstrap test after re-upgrade passed. The interactive operator prompt itself was not automated.
- One Linux pytest integration scenario passed with multiple connections and an isolated runtime peer. Verified restricted grants, duplicate slug, scope and orphan rejection, invalid run states, history mutation denial, custom role remapping, membership revocation, Admin archive restrictions and cross-project rejection. Competing case edits produced one success and one conflict. Competing diagnoses converged. Failed final operation and assertion-result inserts left no partial parent. Verified checked, unchecked and error records, tied timestamps, cursor rejection, omitted versus null bodies, separate changed observations and verdicts, and matching comparison/export projections.
- Restart retained 53 runs and one analysis. pg_dump and pg_restore recovered 53 runs in a second database. Downgrade removed the original application tables without affecting the restored copy. Upgrade, seed and concurrent bootstrap repeated with zero fabricated runs. The optional API started with Send locked. Both workers lacked the database socket and passed restricted probes with new boot IDs after individual kill/start. No new worker execution was enabled by these tests.
- Windows pytest passed 71 tests with one Starlette HTTPX TestClient deprecation warning. Frontend typecheck, two Vitest tests and Vite build passed. No browser E2E or production readiness claim.

### Coverage and next steps

~~~powershell
$env:COVERAGE_FILE='.venv/.coverage'
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=
.venv\Scripts\python -m coverage combine --append --keep .venv/pgcov
.venv\Scripts\python -m coverage xml -o .venv/coverage.xml
.venv\Scripts\python -m coverage report
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
~~~

Linux storage-only pytest measured 490/618 statements. Combined Windows and Linux coverage measured 965/1184 statements (82% rounded) using .coveragerc path mapping. Separate bootstrap, migration, startup and worker processes are outside pytest coverage. Frontend LCOV used the B1/B2 local coverage provider and covered App.tsx only (20/23 lines). No SonarQube scan or new-code gate result. No database-backed route should be enabled before B3c review and verification. Participant review and commit decision pending.

## B3c verification

2026-12-31 IST · Codex IDE session on personal Windows laptop · exact model unknown. The participant approved B3b and requested authenticated persistence, administration, project isolation, frontend integration and verification before commit. No real credentials, live model requests or public deployment used.

Migration 0002, service and dependency layers and the [local HTTP contract](../docs/api.md) replace anonymous in-memory execution. Argon2id and a restricted credential lookup support login. JWT claims identify a live session. Database grants decide actions on each request. The UI uses TanStack Query, typed parsing, scoped keys, account-change invalidation and non-retrying mutations.

### Reproduce from the repository root

Use the [README setup](../README.md). Browser verification requires Windows Docker Desktop, local Chrome and free loopback port 8000. Both Docker suites create disposable projects. The browser suite runs the worker verifier and deliberately restarts its workers.

~~~powershell
.\tests\storage\verify.ps1
$env:COVERAGE_FILE='.venv/.coverage'; .venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=
.venv\Scripts\python -m coverage combine --append --keep .venv/pgcov
.venv\Scripts\python -m coverage xml -o .venv/coverage.xml
.venv\Scripts\python -m coverage report
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run browser
~~~

### Observations

- Docker lifecycle passed. Alembic reported no pending operations. Empty bootstrap refusal was expected. Concurrent initialization, rollback, downgrade and re-upgrade, peer restrictions, restart and separate restore with 53 runs, anonymous rejection and worker recovery passed. Two integration test functions exercise multiple transactions and HTTP scenarios.
- Direct denial matrix covers 20 management routes for anonymous, Developer, Tester, Viewer and custom principals. Scoped foreign references, reserved grants, archive/restore, account disablement, password change/reset, simultaneous refresh replay and competing Admin demotions passed. Only one concurrent refresh succeeded and replay revoked the session.
- Ruff passed. Strict mypy passed on 20 files in the indicated scope. 86 host tests passed with one Starlette HTTPX TestClient deprecation warning. Combined Python statement coverage reached 86% (1,522 of 1,764). Initial tracing missed async continuations. Enabling greenlet and thread tracing for SQLAlchemy produced 82% storage and 89% API/auth in the two Docker reports. XML includes worker modules even though the independent Chrome process contributes no coverage.
- TypeScript passed, eight Vitest tests passed, LCOV generated. Statements 85.28%, lines 87.91%, branches 75.45%. Vite built 172 modules with nonblocking TanStack directive and Zod annotation warnings.
- First Chrome run timed out assigning a role. Updated UUID parsing for stable seeded identifiers and made selectors specific. Two subsequent runs passed. Final run took 1.7 minutes. Checked locked Send, real authenticated execution and persisted history after reload, user creation and Viewer assignment, hidden management navigation, disabled Viewer execution, 375-pixel width, empty localStorage and logout after reload.

### Review limits

Local HTTP only. Protect the signing file and backups. Session throttling is per process. Browser coverage is one Chrome workflow. Audit retention and expired-session cleanup remain operational follow-ups. Archive or permission changes during dispatch can prevent final recording or disclosure. Check history before repeating a request. Execution remains restricted to the seeded synthetic operation. SonarQube, duplication metrics, hotspot review and the new-code quality gate are pending. Review migration grants, session behavior and UI before committing.

## B3c review follow-up — 2026-12-31 IST

Codex used GitHub source access, terminal editing, static parsing and remote feature commits. See [findings](05-review.md), [deferred tests](04-test.md) and [automation](08-automate.md). The earlier personal-laptop test and coverage figures apply only to the earlier source. This head requires fresh verification before merge.

## Independent U1.5 diagnosis

2026-12-31 IST. Codex IDE conversation with Bash and GitHub connector, exact displayed model unknown. Participant requested independent diagnosis development on feature/b4-diagnosis without changing B3c or main. The tracker did not name B4. U1.5 and the January 9–15 roadmap supplied the functional scope.

The configured checkout was absent. Compared available source files with the remote tree using git hash-object, copied project source to a separate temporary directory and created the new branch at remote B3c head 3484235e08b9d1728538186aa9d5f9c4677ece27. The original snapshot and unpublished laptop edits were left alone. Reviewed the existing POST route, fallback repository, pinned revisions, storage projections and permission rules.

Added the independent backend/analysis package, focused tests and a branch-specific hosted push trigger. No new dependency, alternate authorization path, live AI, database writes, service startup or deployment. See [architecture](../docs/architecture.md#independent-u15-failure-diagnosis) for the data boundary and integration dependencies and [test evidence](04-test.md#independent-u15-diagnosis) for verification.
