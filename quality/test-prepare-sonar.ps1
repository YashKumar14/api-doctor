# Synthetic unit-report layout matching the unit-coverage artifact.
$ErrorActionPreference = 'Stop'
$root = (New-Item -ItemType Directory -Path ".venv/coverage-test-$([guid]::NewGuid())").FullName
$out = Join-Path $root 'mapped'
$xmlPath = Join-Path $root 'coverage.xml'
$lcovPath = Join-Path $root 'frontend/coverage/lcov.info'
New-Item -ItemType Directory (Split-Path $lcovPath) -Force | Out-Null
$xml = '<coverage><sources><source>/old</source></sources><packages><package><classes><class filename="backend/api.py"><lines><line number="1" hits="3"/></lines></class></classes></package></packages></coverage>'
$lcov = @('SF:App.tsx', 'DA:1,2', 'BRDA:1,0,0,1', 'end_of_record')

function Invoke-ReportMapping {
    & "$PSScriptRoot/prepare-sonar.ps1" -InputRoot $root -OutputRoot $out
}

function Assert-RejectedReport([string]$Expected) {
    try { Invoke-ReportMapping } catch {
        if ($_.Exception.Message -ne $Expected) { throw }
        return
    }
    throw "Expected rejection: $Expected"
}

Set-Content $xmlPath $xml
Set-Content $lcovPath $lcov
Invoke-ReportMapping
$mapped = [xml](Get-Content "$out/coverage.xml" -Raw)
if ($mapped.coverage.sources.source -ne $PWD.Path -or
    $mapped.coverage.packages.OuterXml -cne ([xml]$xml).coverage.packages.OuterXml) {
    throw 'XML counters or root mismatch'
}
$expected = $lcov -replace '^SF:', 'SF:frontend/'
if (Compare-Object $expected (Get-Content "$out/lcov.info") -SyncWindow 0) {
    throw 'LCOV mismatch'
}
Set-Content $lcovPath ($lcov -replace 'App.tsx', '../App.tsx')
Assert-RejectedReport 'Untracked LCOV path'
Set-Content $lcovPath $expected
$multi = $xml.Replace('<source>/old</source>', '<source>/runner/backend</source><source>/runner/demo-api</source>')
Set-Content $xmlPath ($multi.Replace('backend/api.py', 'worker.py'))
Invoke-ReportMapping
$mapped = [xml](Get-Content "$out/coverage.xml" -Raw)
if ($mapped.SelectSingleNode('//class').filename -ne 'demo-api/worker.py' -or
    $mapped.SelectSingleNode('//line').hits -ne '3') { throw 'Multi-root mapping failed' }
Set-Content $xmlPath ($multi.Replace('backend/api.py', 'api.py').Replace('demo-api', 'backend'))
Assert-RejectedReport 'Ambiguous Python coverage path'
Set-Content $xmlPath ($xml.Replace('backend/api.py', 'backend/missing.py'))
Assert-RejectedReport 'Untracked Python coverage path'
Set-Content $xmlPath $xml
Set-Content $lcovPath 'SF:App.tsx'
Assert-RejectedReport 'Missing line coverage'
Write-Output 'Coverage mapping checks passed'
