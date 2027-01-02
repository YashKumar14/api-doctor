# PowerShell 7. Every run gets a fresh project and private disposable volumes.
$ErrorActionPreference = 'Stop'
if ($env:DOCKER_HOST -or (docker context inspect --format '{{.Endpoints.docker.Host}}') -ne 'npipe:////./pipe/dockerDesktopLinuxEngine') {
    throw 'Use local Docker Desktop'
}
$project = "doctor_test_" + [guid]::NewGuid().ToString('N')
$compose = @('compose','-p',$project,'-f','compose.yaml','-f','compose.storage.yaml','-f','tests/storage/compose.yaml')
function Invoke-TestStack {
    & docker @compose @args
    if ($LASTEXITCODE) { throw "Docker verification failed in $project" }
}
function Test-DatabaseValue([string]$Sql,[string]$Expected) {
    $value = Invoke-TestStack exec -T postgres psql -X -d doctor -Atc $Sql
    if ($value -ne $Expected) { throw "Expected $Expected, got $value" }
}
function Test-EmptySchema {
    Test-DatabaseValue "SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename<>'alembic_version'" '0'
}
$previousKey = $env:DOCTOR_KEY_FILE
try {
$env:DOCTOR_KEY_FILE = ".venv/$project.key"
[IO.File]::WriteAllBytes((Join-Path $PWD $env:DOCTOR_KEY_FILE),[Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
Write-Output "Disposable project $project"
Invoke-TestStack build postgres migrate bootstrap store api
Invoke-TestStack up -d --wait postgres
Test-EmptySchema
Invoke-TestStack run --rm migrate
Invoke-TestStack run --rm migrate alembic check
Test-DatabaseValue "SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename<>'alembic_version'" '17'
Test-DatabaseValue 'SELECT count(*) FROM users' '0'
Test-DatabaseValue 'SELECT count(*) FROM permissions' '15'
Test-DatabaseValue 'SELECT count(*) FROM roles' '4'
& docker @compose run --rm store
if ($LASTEXITCODE -eq 0) { throw "Unbootstrapped store was ready" }
Invoke-TestStack run --rm bootstrap python /checks/bootstrap_demo.py
Invoke-TestStack run --rm migrate python /checks/maintenance.py
Invoke-TestStack run --rm bootstrap python /checks/member.py
Invoke-TestStack run --rm store
New-Item -ItemType Directory -Force .venv/pgcov | Out-Null
Invoke-TestStack run --rm -v "${PWD}/.venv/pgcov:/coverage" -e COVERAGE_CORE=ctrace -e COVERAGE_FILE=/coverage/.coverage.postgres store python -m pytest -p no:cacheprovider -q --cov=storage --cov-config=/checks/coverage.ini --cov-report=term /checks/integration.py
Invoke-TestStack run --rm -v "${PWD}/.venv/pgcov:/coverage" -e COVERAGE_CORE=ctrace -e COVERAGE_FILE=/coverage/.coverage.auth store python -m pytest -p no:cacheprovider -q --cov=auth --cov=api --cov-config=/checks/coverage.ini --cov-report=term /checks/authentication.py
Invoke-TestStack restart postgres
Invoke-TestStack up -d --wait postgres
Invoke-TestStack run --rm store
Test-DatabaseValue 'SELECT count(*) FROM runs' '53'
Test-DatabaseValue 'SELECT count(*) FROM analyses' '1'
# Observe the bounded page queries on synthetic rows. Plans vary with statistics.
$plans = @'
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM audit_logs
ORDER BY created_at DESC, id DESC LIMIT 50;
EXPLAIN (ANALYZE, BUFFERS) SELECT r.id, r.created_at
FROM specifications s JOIN operations o ON o.specification_id = s.id
JOIN test_cases c ON c.operation_id = o.id
JOIN revisions v ON v.case_id = c.id JOIN runs r ON r.revision_id = v.id
WHERE s.project_id = (SELECT id FROM projects WHERE slug = 'local')
AND c.id = (SELECT case_id FROM revisions JOIN runs ON runs.revision_id = revisions.id
            GROUP BY case_id ORDER BY count(*) DESC LIMIT 1)
ORDER BY r.created_at DESC, r.id DESC LIMIT 51;
'@
Invoke-TestStack exec -T postgres psql -X -v ON_ERROR_STOP=1 -d doctor -c $plans
Invoke-TestStack exec -T postgres sh -ec 'umask 077; pg_dump -Fc -f /tmp/fixture.dump doctor; createdb -O doctor_owner restored; pg_restore -e -d restored /tmp/fixture.dump'
Invoke-TestStack run --rm migrate alembic downgrade base
Test-EmptySchema
$restored = Invoke-TestStack exec -T postgres psql -X -d restored -Atc 'SELECT count(*) FROM runs'
if ($restored -ne '53') { throw 'Restored database lost history' }
Invoke-TestStack run --rm migrate
Test-DatabaseValue 'SELECT count(*) FROM projects' '1'
Test-DatabaseValue 'SELECT count(*) FROM users' '0'
Invoke-TestStack run --rm bootstrap python /checks/bootstrap_demo.py
Invoke-TestStack run --rm store
Test-DatabaseValue 'SELECT count(*) FROM runs' '0'
Invoke-TestStack up -d --wait api
Invoke-TestStack exec -T api python -c 'import httpx; assert httpx.get("http://127.0.0.1:8000/api/v1/projects").status_code==401'
$initial = Invoke-TestStack exec -T api python execution.py
foreach ($slot in 'first','second') {
    Invoke-TestStack exec -T $slot python -c 'from pathlib import Path; assert not Path("/var/run/postgresql/.s.PGSQL.5432").exists()'
    Invoke-TestStack kill -s SIGKILL $slot
    Invoke-TestStack start $slot
    $recovered = $false
    for ($i=0; $i -lt 15; $i++) {
        Start-Sleep -Seconds 1
        try { $current = Invoke-TestStack exec -T api python execution.py } catch { continue }
        $index = [int]($slot -eq 'second')
        if ($current.Split(',')[$index] -ne $initial.Split(',')[$index]) {
            $recovered = $true
            break
        }
    }
    if (!$recovered) { throw "No verified recovery for $slot" }
    $initial = $current
}
$api = Invoke-TestStack ps -q api
Invoke-TestStack stop -t 15 api
$exitCode = docker inspect --format '{{.State.ExitCode}}' $api
if ($LASTEXITCODE -or $exitCode -ne '0') { throw "Unexpected API exit: $exitCode" }
Invoke-TestStack up -d --wait api
Invoke-TestStack exec -T api python -c 'import asyncio, execution; assert not asyncio.run(execution.ready())'
Write-Output 'API stopped cleanly and restarted locked'
Invoke-TestStack down -v
Write-Output 'Storage and authentication lifecycle checks passed'
} finally {
    Remove-Item -LiteralPath (Join-Path $PWD ".venv/$project.key") -ErrorAction SilentlyContinue
    $env:DOCTOR_KEY_FILE = $previousKey
}
