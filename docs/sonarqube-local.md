# Local SonarQube Community Build review

This is a proposed single-user evaluation setup. [AD-B3C-SONAR-001](../evidence/04-test.md#ad-b3c-sonar-001) records what ran. No server analysis has been verified. Use PowerShell 7 at the repository root on an approved personal host.

## Stop conditions

Check the [server requirements](https://docs.sonarsource.com/sonarqube-community-build/server-installation/server-host-requirements) and [Linux limits](https://docs.sonarsource.com/sonarqube-community-build/server-installation/pre-installation/linux) before starting. Docker Desktop runs the container on Linux. Small installs need two cores, 4 GB RAM for startup, 30 GB storage and at least 10% free on the data filesystem. Allow additional room for Windows, the scanner and API Doctor. Docker VM capacity and Windows free RAM overlap. Do not add them together.

~~~powershell
docker context show
docker info --format '{{.OSType}} {{.Architecture}} {{.NCPU}} {{.MemTotal}}'
Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory
Get-PSDrive C | Select-Object Used,Free
docker system df
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}'
docker compose exec -T api sh -c 'cat /proc/sys/vm/max_map_count /proc/sys/fs/file-max; grep MemAvailable /proc/meminfo; df -h /'
Get-NetTCPConnection -State Listen -LocalPort 9000 -ErrorAction SilentlyContinue
~~~

Use only the local Docker Desktop Linux context with a free loopback port. The read-only check above uses the running API container to observe its VM. **Stop if vm.max_map_count < 524288, fs.file-max < 131072 or memory is tight.** Use a compatible authorized host. Do not change system settings, bypass Elasticsearch checks or stop the application.

## Server and scanner

[Separate Compose definition](../quality/compose.sonar.yaml) pins the [official server](https://hub.docker.com/_/sonarqube/tags) and [SonarSource CLI image](https://hub.docker.com/r/sonarsource/sonar-scanner-cli/tags) by version and digest. Recheck support when upgrading. The project has its own network and named data, extensions and log volumes. Embedded H2 is for disposable evaluation only. Do not rely on it for long-term release history or upgrade in place. Do not publish the scanner or join the app network.

~~~powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$sq = @('compose','-p','api-doctor-sonar','-f','quality/compose.sonar.yaml')
docker @sq --profile analysis config --quiet
# Only after all host checks pass
docker @sq up -d sonar
Invoke-RestMethod http://127.0.0.1:9000/api/system/status
docker @sq run --rm --no-deps --entrypoint sonar-scanner scanner --version
~~~

Wait for UP. At http://127.0.0.1:9000 complete the initial admin password change privately. Create a fresh local project with key api-doctor-b3c-review, Previous version new-code definition and the Sonar way gate. Inspect the actual assigned gate and small-change conditions. Use a short-lived project analysis token with Execute Analysis only. Never put it in files, arguments, logs, chat or screenshots. Inject with Read-Host below. Docker administrators can inspect running container environments. Revoke after review.

## Compare two snapshots

Community Build lacks [native feature branch and PR analysis](https://community.sonarsource.com/t/community-build-v25-4-0-105899-new-code-setup-for-feature-branch/147512). Use a dedicated project for one ordered history, never the shared main dashboard. [Previous version](https://docs.sonarsource.com/sonarqube-community-build/user-guide/about-new-code) is time-based. Scanning a historical main commit now does **not** backdate the period to its Git commit. Older B3c blame dates can be left out. Record that limitation even if a green gate appears. Compare issue lists and Git changes separately. Do not pass branch or pull request parameters, falsify timestamps, or treat missing new lines as success.

Verify main and candidate SHAs against the intended review refs and require clean independent copies with full Git history. The example assumes the candidate is the current committed HEAD and the coverage files were freshly produced from that same source. A changed source or SHA requires fresh reports. Use new paths if the directories already exist. Never reuse candidate coverage on main.

~~~powershell
git ls-remote --heads origin main feature/b3c-auth-rbac
$base = git rev-parse main
$head = git rev-parse HEAD
git merge-base --is-ancestor $base $head
git diff --exit-code HEAD -- backend demo-api frontend db tests
foreach ($sha in @($base,$head)) {
    $dir = ".venv/review-$sha"
    git clone --local --no-hardlinks --no-checkout . $dir
    git -C $dir checkout --detach $sha
    if ((git -C $dir rev-parse HEAD) -ne $sha -or (git -C $dir status --porcelain)) { throw 'Snapshot mismatch' }
}
~~~

Run the backend, storage, combine, XML and frontend LCOV commands in [verification evidence](../evidence/04-test.md#ad-b3c-ver-002). Ensure both PostgreSQL reports are fresh. Use [the path mapper](../quality/prepare-sonar.ps1) to convert Windows XML roots and frontend-relative LCOV paths for the [Docker scanner](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/scanners/sonarscanner). Originals remain untouched. Only the separate clone, shared settings and normalized candidate reports enter the scanner. The main scan establishes a source baseline only. Its coverage is unknown.

~~~powershell
pwsh -NoProfile -File quality/prepare-sonar.ps1
$settings = (Resolve-Path sonar-project.properties).Path
$reports = (Resolve-Path .venv/sonar-reports).Path
function Invoke-ReviewScan([string]$Revision, [string]$Version, [switch]$Coverage) {
    $source = (Resolve-Path ".venv/review-$Revision").Path
    $mounts = @('-v',"${source}:/usr/src:ro",'-v',"${settings}:/tmp/review.properties:ro")
    $options = @('-Dproject.settings=/tmp/review.properties',
        '-Dsonar.projectKey=api-doctor-b3c-review',"-Dsonar.projectVersion=$Version",
        "-Dsonar.scm.revision=$Revision",'-Dsonar.working.directory=/tmp/scan')
    if ($Coverage) {
        $mounts += @('-v',"${reports}:/reports:ro")
        $options += @('-Dsonar.python.coverage.reportPaths=/reports/coverage.xml',
                      '-Dsonar.javascript.lcov.reportPaths=/reports/lcov.info')
    }
    $env:SONAR_TOKEN = Read-Host 'Local project token' -MaskInput
    try {
        docker @sq run --rm --no-deps -e SONAR_TOKEN @mounts --entrypoint sonar-scanner scanner @options
    } finally {
        Remove-Item Env:SONAR_TOKEN -ErrorAction SilentlyContinue
    }
}
Invoke-ReviewScan $base 'B3b'
# Pause here. Verify completed processing, revision and scope before continuing.
Invoke-ReviewScan $head 'B3c' -Coverage
~~~

Record each task ID, analysis ID, revision and gate separately. A failed gate can still have a completed analysis. Inspect scanner logs for Python and TypeScript indexing, duplicate classifications, SCM, skipped files, missing reports and unresolved paths. Check server file-level line hits against coverage.xml and lcov.info. Keep migration scripts, main.tsx and worker code in scope even when instrumentation is incomplete. Inspect new-code start, lines and issues against git diff --unified=0 main...HEAD and blame before claiming PR coverage. Keep B3c version fixed for correction scans.

Export sanitized results for overall and new issues, vulnerabilities, coverage, duplication and hotspot status. Independently require zero new issues and vulnerabilities, all relevant hotspots reviewed, new coverage ≥80% and duplication ≤3%. Record missing metrics as pending. Stop only this server with docker @sq stop sonar. Keep volumes.
