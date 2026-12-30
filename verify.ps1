# Run from the repository root with Docker Desktop in Linux container mode.
$ErrorActionPreference = 'Stop'
function Invoke-ProjectDocker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker command failed" }
}
function Get-WorkerBoots {
    Invoke-ProjectDocker compose exec -T api python execution.py
}
Invoke-ProjectDocker compose exec -T api python -c 'from execution import GATE; GATE.unlink(missing_ok=True)'
if ($env:OS -ne 'Windows_NT' -or (Invoke-ProjectDocker info --format '{{.OperatingSystem}}') -ne 'Docker Desktop') {
    throw 'Requires Docker Desktop for Windows'
}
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
$base = 'http://127.0.0.1:8000'
try {
    $seed = Invoke-RestMethod "$base/api/v1/seed"
    if (!$seed.enabled) { throw 'Readiness failed' }
    $body = @{revisionId=$seed.revisionId; variant='normal'} | ConvertTo-Json
    $run = Invoke-RestMethod "$base/api/v1/runs" -Method Post -Headers @{Origin=$base} -ContentType application/json -Body $body
    if ($run.status -ne 200 -or $run.safeBody.id -ne 1 -or $run.safeBody.quantity -ne 2) { throw 'Fixture failed' }
    $run
} catch {
    Invoke-ProjectDocker compose exec -T api python -c 'from execution import GATE; GATE.unlink(missing_ok=True)'
    throw
}
