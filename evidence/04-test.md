# Test — B3c review head

Local execution of the commands below is deferred to the personal Windows laptop after 21:00 IST. The [previous Windows results](03-build.md#b3c-verification) predate the review changes. See [hosted CI results](08-automate.md) for the separate Linux unit runs. Use a fresh checkout of the pushed head with a new virtual environment to avoid combining stale coverage, PowerShell 7 and README prerequisites. Stop on each error. Keep local signing keys and database volumes out of Git.

~~~powershell
git status -sb
git fetch origin
git switch feature/b3c-auth-rbac
if ((git rev-parse HEAD) -ne (git rev-parse origin/feature/b3c-auth-rbac)) { throw "Review head mismatch" }
git rev-parse HEAD
git diff --check origin/main...HEAD
python --version
node --version
npm.cmd --version
docker version
docker compose version
python -m venv .venv
.venv\Scripts\python -m pip install -c quality/python-constraints.txt -r requirements-dev.txt
.venv\Scripts\python -m pip check
npm.cmd --prefix frontend ci --legacy-peer-deps
npm.cmd --prefix quality install --ignore-scripts --no-audit --no-fund
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql
pwsh -NoProfile -File .\tests\storage\verify.ps1
$env:COVERAGE_FILE='.venv/.coverage'
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=term-missing
.venv\Scripts\python -m coverage combine --append --keep .venv/pgcov
.venv\Scripts\python -m coverage xml -o .venv/coverage.xml
.venv\Scripts\python -m coverage report
node quality/node_modules/eslint/bin/eslint.js --config quality/eslint.config.mjs "frontend/*.{ts,tsx}"
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run browser
if (!(Test-Path .venv/coverage.xml) -or !(Test-Path frontend/node_modules/.coverage/lcov.info)) { throw "Missing coverage" }
sonar-scanner -D"sonar.host.url=http://localhost:9000" -D"sonar.qualitygate.wait=true"
~~~

The disposable storage script runs Docker Desktop Linux containers, upgrade head, alembic check, owner cleanup smoke checks with rollback, storage and auth pytest, restart, restore, downgrade base and re-upgrade, then worker recovery. Never point downgrade at retained data. The Playwright workflow needs local Chrome, Docker Desktop and port 8000. Recheck keyboard focus and narrow layouts manually. Confirm coverage source paths in both reports before analysis.

Use only an approved free local SonarQube server with scanner authentication supplied privately. Establish the main baseline before analyzing the feature in a separate local project or a supported branch configuration. Verify the new-code definition against the PR. Require zero new issues, all new hotspots reviewed, coverage ≥80% and duplication ≤3% on new code. Inspect metrics even when the gate skips small changes. No server, scanner or verified baseline was available to this review under the office restriction.

### Verification boundaries

Use a fresh clone of the feature branch. If the remote head differs, stop and reconcile it before running tests. Use PowerShell 7.4+ with `$PSNativeCommandUseErrorActionPreference = $true` and `$ErrorActionPreference = 'Stop'` for ordinary checks. Run the lifecycle script separately in a fresh PowerShell process with its own exit handling because it expects one readiness check to fail before bootstrap.

The exact destructive subcommands run only inside the randomly named disposable stack created by tests/storage/verify.ps1. Inspect its log for all of these steps. Do not copy them into a persistent stack.

~~~powershell
Invoke-TestStack run --rm migrate
Invoke-TestStack run --rm migrate alembic check
Invoke-TestStack run --rm migrate python /checks/maintenance.py
Invoke-TestStack run --rm migrate alembic downgrade base
Test-EmptySchema
Invoke-TestStack run --rm migrate
~~~

The migrate service defaults to alembic upgrade head. The script supplies the bootstrap fixtures, PostgreSQL coverage volumes and full test invocations. Playwright calls verify.ps1 on its own disposable browser stack. Confirm locked Send before verification, worker restart and IP denial, then authenticated execution and persisted history. Do not reuse an existing database for either test.

CI pins Python 3.13.18 and Node 24.24.0 to the successful Linux run. Record Windows versions and any platform-only packages. Check GitHub Actions for the exact PR head and compare both coverage report paths against sonar-project.properties. Use a private SONAR_TOKEN and a preconfigured local server on port 9000 only. Verify the new-code baseline, hotspot dispositions and metrics in the server UI. Never commit scanner credentials.

## Independent U1.5 diagnosis

Local checks on the office device were static only. Python ast.parse accepted the four new analysis files and tests/test_diagnosis.py. The original B3c personal verification checklist above still applies to its own branch. On a personal laptop with the existing development environment, select feature/b4-diagnosis and run the following from the repository root.

~~~powershell
git diff --check origin/feature/b3c-auth-rbac...HEAD
.venv\Scripts\ruff check backend/analysis tests/test_diagnosis.py
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/analysis backend/api.py
.venv\Scripts\python -m pytest -q tests/test_diagnosis.py --cov=backend/analysis --cov-report=term-missing
.venv\Scripts\python -m pytest -q
~~~

The unit tests use synthetic snapshots and mock providers. No database, worker or external account is required for them. An authenticated failed-run workflow, cross-project denial, replay of stored analyses, concurrency and the UI remain deferred integration checks. SonarQube new-code coverage, duplication and hotspot review are pending.

[Hosted run 52943460465](https://github.com/YashKumar14/api-doctor/actions/runs/52943460465) on 63c9769 passed Ruff, strict mypy (25 files), offline SQL generation, 170 pytest tests with one warning, ESLint, TypeScript, 10 Vitest tests and the production build. The 37 diagnosis cases covered all 112 analysis statements. Overall Python statement coverage was 72%. This was before adding the mixed-failure regression. Statement coverage alone does not establish the SonarQube gate.

[Hosted run 52943708361](https://github.com/YashKumar14/api-doctor/actions/runs/52943708361) succeeded on [d7469a3](https://github.com/YashKumar14/api-doctor/commit/d7469a35bf92081f9965c50dbcff84c07a877a60) including the mixed-failure regression. Pytest passed 171 tests with one Starlette TestClient deprecation warning. The suite includes 38 diagnosis cases. All 112 statements across the four analysis files executed. Python overall covered 1,393 of 1,933 statements (72% rounded). Vitest passed 10 tests with 85.39% statements, 88.01% lines and 74.89% branches. [Coverage artifact](https://github.com/YashKumar14/api-doctor/actions/runs/52943708361/artifacts/18320703890) has limited retention. These results do not cover runtime integration, branch coverage of diagnosis or the SonarQube gate.
