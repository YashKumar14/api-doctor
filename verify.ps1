# Run from the repository root with Docker Desktop in Linux container mode.
$ErrorActionPreference = 'Stop'
function Invoke-ProjectDocker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed" }
}
function Get-WorkerBoots {
    Invoke-ProjectDocker compose exec -T api python execution.py
}

if (-not $IsWindows -or (Invoke-ProjectDocker info --format '{{.OperatingSystem}}') -ne 'Docker Desktop') {
    throw 'Requires Docker Desktop for Windows'
}
$endpoint = Invoke-ProjectDocker context inspect --format '{{.Endpoints.docker.Host}}'
if ($env:DOCKER_HOST -or $endpoint -ne 'npipe:////./pipe/dockerDesktopLinuxEngine') {
    throw 'Use the local desktop-linux context without a DOCKER_HOST override'
}
Invoke-ProjectDocker compose exec -T api python -c 'from execution import GATE; GATE.unlink(missing_ok=True)'
$base = 'http://127.0.0.1:8000'
$locked = Invoke-RestMethod "$base/api/v1/seed"
if ($locked.enabled -ne $false) { throw 'Expected disabled execution before verification' }
$body = @{revisionId=$locked.revisionId; variant='normal'} | ConvertTo-Json
$denied = Invoke-RestMethod "$base/api/v1/runs" -Method Post -Headers @{Origin=$base} -ContentType application/json -Body $body -SkipHttpErrorCheck -StatusCodeVariable status
if ($status -ne 503 -or $denied.code -ne 'isolation_unverified') {
    throw 'API did not reject unverified execution'
}
Write-Output 'Loopback API rejected unverified execution with HTTP 503'
$before = Get-WorkerBoots
foreach ($service in 'first','second') {
    $id = Invoke-ProjectDocker compose ps -q $service
    if ((Invoke-ProjectDocker inspect --format '{{.HostConfig.NetworkMode}}' $id) -ne 'none') {
        throw 'Worker has networking'
    }
    Invoke-ProjectDocker compose kill -s SIGKILL $service | Out-Null
    Invoke-ProjectDocker compose start $service | Out-Null
    $index = [int]($service -eq 'second')
    $recovered = $false
    for ($i=0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 1
        try { $after = Get-WorkerBoots } catch { continue }
        if ($after.Split(',')[$index] -ne $before.Split(',')[$index]) {
            $recovered = $true
            break
        }
    }
    if (!$recovered) { throw "Worker recovery failed: $service" }
    $before = $after
    Write-Output "$service recovered with socket mode 0600 and IP sockets denied"
}
Invoke-ProjectDocker compose exec -T api python -c 'import sys; from execution import GATE; GATE.write_text(sys.argv[1])' $after
try {
    $seed = Invoke-RestMethod "$base/api/v1/seed"
    if (!$seed.enabled) { throw 'Readiness failed' }
    $run = Invoke-RestMethod "$base/api/v1/runs" -Method Post -Headers @{Origin=$base} -ContentType application/json -Body $body
    if ($run.status -ne 200 -or $run.safeBody.id -ne 1 -or $run.safeBody.quantity -ne 2) { throw 'Fixture failed' }
    $run
} catch {
    Invoke-ProjectDocker compose exec -T api python -c 'from execution import GATE; GATE.unlink(missing_ok=True)'
    throw
}
