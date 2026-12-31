# Test — B3c review head

Local execution of the commands below is deferred to the personal Windows laptop after 21:00 IST. The [previous Windows results](03-build.md#b3c-verification) predate the review changes. See [hosted CI results](08-automate.md) for the separate Linux unit runs. Use a clean checkout of the pushed head, PowerShell 7 and README prerequisites. Stop on each error. Keep local signing keys and database volumes out of Git.

~~~powershell
git status -sb
git fetch origin
git rev-parse HEAD
git diff --check origin/main...HEAD
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pip check
npm.cmd --prefix frontend ci --legacy-peer-deps
npm.cmd --prefix quality install --ignore-scripts --no-audit --no-fund
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m mypy --strict --platform linux --follow-imports=silent backend/storage backend/auth backend/api.py
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql
.\tests\storage\verify.ps1
$env:COVERAGE_FILE='.venv/.coverage'
.venv\Scripts\python -m pytest -q --cov=backend --cov=demo-api --cov-report=
.venv\Scripts\python -m coverage combine --append --keep .venv/pgcov
.venv\Scripts\python -m coverage xml -o .venv/coverage.xml
.venv\Scripts\python -m coverage report
node quality/node_modules/eslint/bin/eslint.js --config quality/eslint.config.mjs "frontend/*.{ts,tsx}"
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test -- --coverage --coverage.reporter=lcov --coverage.reporter=text --coverage.reportsDirectory=node_modules/.coverage
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run browser
sonar-scanner
~~~

The disposable storage script runs Docker Desktop Linux containers, upgrade head, alembic check, owner cleanup smoke checks with rollback, storage and auth pytest, restart, restore, downgrade base and re-upgrade, then worker recovery. Never point downgrade at retained data. The Playwright workflow needs local Chrome, Docker Desktop and port 8000. Recheck keyboard focus and narrow layouts manually. Confirm coverage source paths in both reports before analysis.

Use only an approved free local SonarQube server with scanner authentication supplied privately. Establish the main baseline before analyzing the feature in a separate local project or a supported branch configuration. Verify the new-code definition against the PR. Require zero new issues, all new hotspots reviewed, coverage ≥80% and duplication ≤3% on new code. Inspect metrics even when the gate skips small changes. No server, scanner or verified baseline was available to this review under the office restriction.
