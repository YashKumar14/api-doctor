# Test — B3c review head

## AD-B3C-VER-001

31 December 2026 IST · Codex in local VS Code workspace, model unknown · Windows PowerShell 7.6.11, Python 3.13.17, Node 24.6.0, Docker Desktop Engine 29.10.2, Compose 5.8.1. Clean starting HEAD `7f06a1cd61ac1c35632fe742d018668b2c85175f` on feature/b3c-auth-rbac matched [draft PR 1](https://github.com/YashKumar14/api-doctor/pull/1). [Hosted B3c quality](https://github.com/YashKumar14/api-doctor/actions/runs/52964709790) succeeded at this SHA. No branch or PR changes.

### Local results at this SHA

Used the commands in this record's initial PowerShell sequence from constrained pip install through browser testing, plus both Compose config checks and the supplement build. Reused the existing checkout, virtual environment and frontend dependencies, skipping frontend ci. Installed quality tooling locally. Python and Node differ from hosted pins. Coverage combine read two freshly generated PostgreSQL files. Local logs and reports are ignored.

| Check | Observed result |
| --- | --- |
| pip check, Ruff, strict mypy, offline Alembic SQL | Passed, 23 files typed |
| pytest | 164 passed, Starlette TestClient deprecation warning, 1371/1905 statements |
| Docker config and build, storage verifier | Passed. No Alembic drift. Fresh migration, bootstrap and restricted peer, maintenance, restart, 53 restored runs, downgrade to empty and re-upgrade, worker kill and recovery. Both database suites passed. Concurrent refresh produced 200 and 401. |
| Combined Python | 1663/1905 statements (87.3%) in .venv/coverage.xml. Worker process uninstrumented. |
| ESLint, TypeScript, Vitest, Vite | Passed, 14 tests. LCOV in frontend/node_modules/.coverage/lcov.info. Statements 85.23%, branches 75.10%, lines 87.45%. Nonfatal bundle warnings for dependency directives and annotations. |
| Chrome Playwright | 1 passed. Locked before verification, worker restart, Send, saved history, Admin and Viewer restrictions, logout, empty localStorage and 375px layout. |

### Supplemental local checks

The uncommitted test addition in tests/storage/authentication.py ran with unchanged application code. Ruff and the full storage verifier passed again. A row lock caused a safe 503 on reset without invalidating the member session. After release the retry succeeded, its request ID matched the newest audit event, offset 1 shifted the page and offset 100001 returned 422. The combined XML above predates this addition.

Temporary Playwright instrumentation used `npm.cmd --prefix frontend run browser -- --config verification-config.mjs` on disposable projects. With DOCTOR_ACCESS_SECONDS=120, DOCTOR_SESSION_SECONDS=3600, DOCTOR_DB_POOL_SIZE=2, DOCTOR_AUTH_PER_ACCOUNT=5, DOCTOR_RUNS_PER_MINUTE=10 and DOCTOR_EXECUTION_SECONDS=3, the workflow passed. Refresh returned 200 after 95.891 seconds. Tab moved focus. The synthetic password was absent from sampled logs and neither worker exposed JWT or KEY_FILE variable names. GET health accepted a different Origin as designed for reads and rejected a different Host with 403. This did not measure a full hour or exhaust each rate limit. `docker @stack run --rm --no-deps -T -e DOCTOR_ACCESS_SECONDS=9999 api` exited 1 during settings validation.

A second temporary browser run mounted a test-only worker copy with a 3-second delay before fixture execution. After the dispatch marker, Docker sent SIGTERM to that disposable API. One POST returned 201, API exit 0, one saved run after restart, no replay and Send locked. This was a single in-flight request. The temporary harness was removed from the frontend.

### Acceptance and remaining gates

Started Docker Desktop, used README private key creation and fresh PostgreSQL migration, then interactive bootstrap. The store refused readiness before bootstrap and passed afterward. Used README stack variables and the following commands with default settings.

~~~powershell
docker @stack run --rm store
docker @stack up -d --build --force-recreate --no-deps first second api
pwsh -NoProfile -File .\verify.ps1
curl.exe -s -o NUL -w "%{http_code}" -H 'Origin: http://example.invalid' -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8000/api/v1/auth/refresh
curl.exe -s -o NUL -w "%{http_code}" -H 'Host: example.invalid' http://127.0.0.1:8000/api/v1/health
~~~

Both workers recovered with 0600 sockets and denied IP sockets. Gate verified. Only 127.0.0.1:8000 published. GET / and /api/v1/health returned 200, anonymous projects 401, both invalid header probes 403 with request IDs. No base64 or base64url signing key marker in sampled Compose logs or built assets. Tracked filename check found no .env, .secrets, key or PEM files. This is a limited check.

**Release blocked.** High priority for the local operator: `curl.exe -sS http://127.0.0.1:9000/api/system/status` failed to connect, sonar-scanner missing from PATH and SONAR_TOKEN absent. This record requires a preconfigured local server. No scan, baseline, new-code metrics, issue or hotspot review. Configure privately and run the scanner command above. Manual frontend/backend acceptance remains open. Reviewer to finish the [readiness register](../docs/production-readiness.md), including contrast and keyboard review, dependency provenance and load testing. Recheck the final committed head before changing draft status.

## Original verification plan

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

## AD-B3C-VER-002

2027-01-02 IST · Codex IDE session, exact model unknown. Personal Windows laptop authorized by participant. Base f3cf9b44b2ced77a967f318adf7d0c4de2d61acb, plus local changes listed in [review](05-review.md#ad-b3c-ver-002). Application source unchanged. [Hosted quality](https://github.com/YashKumar14/api-doctor/actions/runs/53279475639) succeeded on the base only. PR #1 open, draft and unmerged when checked. GitHub connector fetch_pr and fetch_commit_workflow_runs, git status -sb -uall, git branch -avv, git rev-parse HEAD and git ls-remote --heads origin main feature/b3c-auth-rbac feature/b4-diagnosis confirmed tips matched. No pull needed. Main 42b8d9b and B4 a0b394b preserved.

### Commands and results

Reused local checkout, .venv and node_modules. No clean install. PowerShell 7.6.11, Python 3.13.17, Node 24.6.0, npm 11.5.1, Docker Desktop Engine 29.10.2, Compose 5.8.1. Docker was stopped. Ran docker desktop start. Windows sandbox denied Docker pipe access, pytest temporary files (153 passed, 11 setup errors) and esbuild spawn. Authorized reruns succeeded. Commands below omit output redirection to ignored logs.

~~~powershell
docker version --format '{{.Server.Version}}'
docker compose version
docker compose config -q
docker compose -f compose.yaml -f compose.storage.yaml config -q
.venv\Scripts\python -m pip check
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py backend/settings.py backend/correlation.py
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql | Out-Null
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
node --check frontend/browser.mjs
npm.cmd --prefix frontend run browser
~~~

- pip check, Ruff, strict mypy (23 files), offline migration SQL and pytest passed. 164 passed, Starlette TestClient deprecation warning. Host 1371/1905 statements. Disposable storage and auth suites each passed one integration test. Alembic check reported no drift. Upgrade, concurrent bootstrap, Unix peer access, maintenance, restart, pg_dump/restore with 53 runs, downgrade to empty, re-upgrade, worker recovery and project teardown passed. Both pgcov files had fresh timestamps before combine. XML 1664/1905 (87.35%), worker process uninstrumented.
- Tests cover JWT lifetime and invalid claims, refresh race/replay, password reset contention, revocation, denial across projects and management roles, archive and audit paging. Expiry used controlled tests, no full session wait. See tests/test_auth.py, test_session_policy.py, test_b1.py, test_settings.py and tests/storage/authentication.py.
- ESLint, TypeScript and production build passed with nonfatal dependency directive/annotation warnings. Vitest initially 14 passed, then 15 after the new pending/403/retry test. Final statements 86.24%, branches 76.32%, functions 79.81%, lines 240/271 (88.56%). XML filenames include backend/ and LCOV uses frontend-relative names. Verify scanner resolution before relying on imported coverage.
- Expanded Playwright workflow passed once in Chrome (53 s). Disposable app verified locked Send, worker restart, saved response and invalidation before reload, persistent history, custom role and project creation, project switching without old history, account creation, Viewer assignment and denial, 375px width, password change, sign-in with replacement and logout. Session failure/no replay, short refresh schedule and query clearing also covered in Vitest. Browser run preceded the last test-only Vitest addition.
- SonarQube **unavailable**. Get-Command sonar-scanner found no scanner, docker image ls showed no Sonar image and curl.exe -sS --max-time 3 http://localhost:9000/api/system/status could not connect. No approved running server, credentials or verified main baseline identified. No trial or installation. Gate, new issues, hotspot dispositions, new-code coverage and duplication unknown. Overall coverage cannot establish the gate.

### Retained acceptance stack

After Docker startup the old API and PostgreSQL showed exit 255. Cause unconfirmed. Existing private key reused. No migration, restore, credential reset or downgrade on retained data. PostgreSQL recovered and store verified the restricted peer and seed. Recreated API and workers after the disposable browser stack exited.

~~~powershell
$env:DOCTOR_KEY_FILE=Join-Path $env:LOCALAPPDATA 'API-Doctor/jwt'
$stack=@('compose','-f','compose.yaml','-f','compose.storage.yaml')
docker @stack config --quiet
docker @stack up -d --wait postgres
docker @stack run --rm store
docker @stack up -d --build --force-recreate --no-deps --wait first second api
docker @stack ps
pwsh -NoProfile -File .\verify.ps1
$base='http://127.0.0.1:8000'; foreach($path in '/','/api/v1/health','/api/v1/projects'){curl.exe -sS -o NUL -w "$path %{http_code}\n" "$base$path"}; curl.exe -sS -o NUL -w "Host %{http_code}\n" -H 'Host: example.invalid' "$base/api/v1/health"; curl.exe -sS -o NUL -w "Origin %{http_code}\n" -H 'Origin: http://example.invalid' -H 'Content-Type: application/json' -d '{}' "$base/api/v1/auth/refresh";
docker @stack run --rm --no-deps -T -e DOCTOR_ACCESS_SECONDS=9999 api
~~~

API and DB healthy. Workers restarted with 0600 sockets, networking disabled and IP sockets denied. Gate verified. Only 127.0.0.1:8000 published. HTTP results in order 200, 200, 401, 403, 403. Invalid setting exited 1 twice with Out of range: DOCTOR_ACCESS_SECONDS. Initial probe expected different wording. Sampled docker @stack logs --since 10m --no-color and frontend/dist/assets/* contained neither base64 nor URL-safe signing key marker. Logs included request correlation. Both workers passed an environment-name check for absent JWT and KEY_FILE names.

### Participant acceptance pending

- [ ] Open http://127.0.0.1:8000/ and http://127.0.0.1:8000/api/v1/health. Use the existing private account and synthetic data only.
- [ ] Verify keyboard navigation, focus, zoom, long names, screen reader feedback and narrow layout. Check loading, denied, error and retry messages.
- [ ] Confirm one Send in Local demo, unchecked result, reload history, switch projects, verify isolation and return. Check archive and restore with disposable data.
- [ ] As Admin inspect users, roles, assignments and audit attribution. As a test Viewer confirm management and Send denied. Exercise password change on a disposable account, logout and session expiry.
- [ ] Record acceptance and unresolved issues. Repeat required hosted, local and Sonar checks on the participant-approved final commit before merge.

## AD-B3C-SONAR-001

2027-01-02 IST · Codex IDE, model unknown. Follow-up to AD-B3C-VER-002. git status -sb, git branch -avv, git rev-parse HEAD and git ls-remote --heads origin main feature/b3c-auth-rbac feature/b4-diagnosis confirmed clean initial B3c ae09d916a6634d2f0f22a0ac704de36cf49ba3a1, main 42b8d9bfd5d7116428ef8b0d0062b8abd94f4f34 and diagnosis a0b394bddd1846a0c448f401fd338e09eb980c20. GitHub fetch_pr and fetch_commit_workflow_runs showed open draft PR #1 and [successful quality run 53286744059](https://github.com/YashKumar14/api-doctor/actions/runs/53286744059) for ae09d91. Hosted results exclude the local proposal. No application source changes.

### Sonar preflight

Ran the resource checks in the [local guide](../docs/sonarqube-local.md) using Docker Desktop. Linux x86_64, 12 virtual CPUs, VM 7.60 GiB with 6.65 GiB initially available. Windows total 15.68 GiB, free 2.53 GiB initially and 2.46 GiB on recheck. C drive about 102 GiB free, Docker overlay 952 GiB available. Four application containers initially used about 167 MiB combined. Host and VM memory are not additive. Linux fs.file-max 794247 exceeds 131072. vm.max_map_count was 262144 twice, below 524288. Port 9000 had no listener. No system changes, paid services, server start, scanner execution or credentials.

Queried Docker Hub v2 repositories/library/sonarqube/tags and repositories/sonarsource/sonar-scanner-cli/tags with Invoke-RestMethod. Pinned Community Build 26.12.0.136340 and scanner image 12.5.0.4351_8.5.0 by matching registry digests. docker compose -p api-doctor-sonar -f quality/compose.sonar.yaml --profile analysis config --quiet exited 0. PowerShell parser accepted all four guide blocks. Startup, image execution, report import and runtime compatibility remain unverified.

git merge-base --is-ancestor main HEAD passed. git clone --no-hardlinks --no-checkout --local . .venv/sonar-main succeeded after a sandbox signal-pipe denial. git -C .venv/sonar-main checkout --detach 42b8d9bfd5d7116428ef8b0d0062b8abd94f4f34 produced a clean copy with matching main tree d2f5d1b19289ebd033c4218ea74cc49326acfb91. Git baseline only. **Sonar analyzed SHA, analysis IDs, overall and new metrics, issue counts, vulnerabilities, hotspots, duplication and configured gate are all unavailable.** No screenshots of a dashboard exist.

### Local reruns

Reused VER-002 tools and dependencies. Ran the following from the root with the modified storage verifier in its randomly named project, separate from the running app.

~~~powershell
.venv\Scripts\python -m pip check
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py backend/settings.py backend/correlation.py
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql | Out-Null
$env:COVERAGE_FILE='.venv/.coverage-sonar'
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=term-missing
pwsh -NoProfile -File .\tests\storage\verify.ps1
.venv\Scripts\python -m coverage combine --append --keep .venv/pgcov/.coverage.postgres .venv/pgcov/.coverage.auth
.venv\Scripts\python -m coverage xml -o .venv/coverage.xml
.venv\Scripts\python -m coverage report
node quality/node_modules/eslint/bin/eslint.js --config quality/eslint.config.mjs "frontend/*.{ts,tsx}"
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
npm.cmd --prefix frontend run build
pwsh -NoProfile -File quality/prepare-sonar.ps1
~~~

- pip check, Ruff, strict mypy (23 files) and offline SQL passed. pytest 164 passed with TestClient deprecation warning. Storage and auth each passed one integration suite. Upgrade, drift, restore, downgrade, worker recovery, API stop/restart and teardown succeeded. Initial combine by directory found no data because the host filename prefix differed. Combining both fresh files explicitly succeeded. Host 1371/1905, combined 1664/1905 statements (87.35%).
- ESLint, TypeScript, Vitest 15/15 and Vite build passed with existing dependency warnings. LCOV and V8 summary showed 240/271 lines (88.56%), 257/298 statements (86.24%), 187/245 branches (76.32%) and 87/109 functions (79.81%).
- Mapped 32 XML and four LCOV files to tracked paths. PowerShell compared XML packages and LCOV after reversing only the source prefix. All counters unchanged. An independent Python check intersected git diff --unified=0 main...HEAD added line ranges with XML line hits and LCOV DA records. Among instrumented changed lines only, Python 758/803 and frontend 239/270 had hits. Changed migrations 0002.py, 0003.py and frontend/main.tsx have no line records. Do not use this partial line count for Sonar new-code acceptance.
- Inline Node Playwright with local Chrome, isolated signed-out session, no credentials. At 320, 375, 768 and 1280 px by 720, document width equaled viewport width and both inputs had labels. Three Tab presses at 1280 focused username, password and submit with solid outlines. Full authenticated browser suite remains VER-002 evidence. No repeat against occupied port 8000. curl.exe -fsS http://127.0.0.1:8000/api/v1/health returned ok true. Both workers stayed up and API and database remained healthy.

## AD-B3C-SONAR-CLOUD-002

2027-01-02 IST · Codex IDE, model unknown. Local checks on 0d0bb1a plus proposed workflow, mapping and documentation changes. See [automation record](08-automate.md#ad-b3c-sonar-cloud-002).

~~~powershell
$env:COVERAGE_FILE='.venv/cloud-check/.coverage'; .venv\Scripts\python -m pytest -q --basetemp=".venv/cloud-check/pytest-$([guid]::NewGuid())" --cov=backend --cov=demo-api --cov-report=xml:.venv/cloud-check/coverage.xml --cov-report=term-missing
$env:COVERAGE_FILE='.venv/cloud-check/.coverage'; .venv\Scripts\python -m pytest -q tests/test_auth.py tests/test_auth_http.py tests/test_management_policy.py tests/test_session_policy.py tests/test_contracts.py --cov=backend --cov=demo-api --cov-report=xml:.venv/cloud-check/coverage.xml
pwsh -NoProfile -File quality/test-prepare-sonar.ps1
./quality/prepare-sonar.ps1 -InputRoot .venv/cloud-check -OutputRoot .venv/cloud-check/out
./quality/prepare-sonar.ps1
.venv\Scripts\python .venv/cloud-check/verify.py
git diff --check
~~~

Full pytest encountered WinError 5 on sandbox temporary directories and exited 1. No elevation. The second command passed 111 targeted tests with a cache warning. Used that fresh multi-root XML and a copy of the previous local frontend LCOV at .venv/cloud-check/frontend/coverage/lcov.info as fixtures. No hosted metric inferred. The fallback used existing combined local reports.

PowerShell mapping tests passed for repository paths, multiple roots, preserved counts, invalid and ambiguous paths and missing line records. Both real report layouts mapped 32 Python and four frontend files. An ignored, local-only verification helper compared XML attributes except rewritten paths and LCOV after reversing SF prefixes. Counters matched. PyYAML BaseLoader parsed full and bootstrap YAML. Checked full SHA pins and secret placement and evaluated the trusted-job Boolean expression with nine cases covering main and feature pushes, manual dispatch, owner, fork, Dependabot actor and author, other actor and author. All matched expected policy. This simulation does not exercise the GitHub expression engine. actionlint unavailable. No dependency installation or system changes. Hosted execution still pending.
