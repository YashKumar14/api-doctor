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
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py backend/settings.py backend/correlation.py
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

### Configuration verification

The [hosted workflow on d0b8e50](https://github.com/YashKumar14/api-doctor/actions/runs/52955085797) passed 160 pytest tests (one existing Starlette warning) and 12 Vitest tests. Python statement coverage was 71%, including 52/52 settings statements. Frontend statements were 84.42%, lines 86.45% and branches 74.89%. These figures precede two follow-up tests for readiness and absolute expiry. See the current PR head for final hosted checks.

Run the complete checklist above on the personal laptop with default values first. The following additional checks require a personal Windows environment. The Compose template validation does not require displaying secret file contents.

~~~powershell
.venv\Scripts\python -m pytest -q tests/test_settings.py tests/test_session_policy.py tests/test_auth_http.py tests/test_auth.py tests/test_b1.py
npm.cmd --prefix frontend test -- App.test.tsx
docker compose --env-file .env.example -f compose.yaml -f compose.storage.yaml config --quiet
~~~

After the README key setup, validate the effective stack with `docker @stack config --quiet`. In a separate disposable stack, check that changing DOCTOR_ACCESS_SECONDS to 120 schedules refresh at about 96 seconds. Test a session capped at 3600 seconds, a smaller pool, lower admission rates and a shortened worker deadline. Verify invalid overrides stop startup before requests are served. Check actual peer role, socket permissions, denied IP sockets, worker restart, exact Host/Origin rejection and absence of secret values in browser assets, worker environments and logs. Restore defaults, recreate affected containers and rerun verification. Never print the signing file. Docker, PostgreSQL, browser E2E and SonarQube remain pending.

## AD-B3C-AUD-001 verification supplement

Use the full personal-laptop sequence above on the final SHA. Before the disposable stack run, check the merged config and rebuild all affected targets locally on the personal laptop only.

~~~powershell
docker compose -f compose.yaml -f compose.storage.yaml -f tests/storage/compose.yaml config --quiet
docker compose -f compose.yaml -f compose.storage.yaml -f tests/storage/compose.yaml build first second api store
~~~

After bootstrap in a disposable stack, check API health before worker verification and confirm Send remains blocked. Run the normal verifier. Use synthetic data to verify audit correlation, two simultaneous refreshes, lock contention during password reset, marker-free container logs, keyboard and narrow layout, audit paging and shutdown during an in-flight request. Confirm recovery, no mutation replay and fresh boot checks. Record observed results separately. Never copy raw logs containing secrets. These container, browser, real database and Sonar checks remain pending.

Hosted Linux results for AD-B3C-AUD-001 follow the commands in .github/workflows/quality.yml. [Baseline 3d12e07](https://github.com/YashKumar14/api-doctor/actions/runs/52955434819) passed 162 pytest and 12 Vitest. [cb847af](https://github.com/YashKumar14/api-doctor/actions/runs/52963934462) passed 162 and 14. [7d75966](https://github.com/YashKumar14/api-doctor/actions/runs/52964158714) failed Ruff BLE001 before Python tests. The frontend still passed 14. [847c34b](https://github.com/YashKumar14/api-doctor/actions/runs/52964381701) passed Ruff, strict mypy on 23 files, offline Alembic SQL, 164 pytest with one Starlette warning, ESLint, TypeScript, 14 Vitest and Vite build. Python statements 1371/1905 (72%), UI statements 85.23%, branches 75.10%, lines 87.45%. These are unit totals. Check PR 1 for the final documentation and container revision.
