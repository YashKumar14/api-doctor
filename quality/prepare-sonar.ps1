# Run from the repository root after both local coverage suites.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$tracked = git ls-files -- backend demo-api frontend
$xml = [xml](Get-Content -Raw .venv/coverage.xml)
$lcov = Get-Content frontend/node_modules/.coverage/lcov.info
$classes = $xml.SelectNodes('//class')
if (!$classes.Count -or !($lcov -match '^SF:')) { throw 'Empty coverage input' }

# Keep the original reports intact. The scanner sees the checkout at /usr/src.
foreach ($node in $classes) {
    $path = $node.filename.Replace('\', '/')
    if ($path -cnotin $tracked) { throw "Untracked Python coverage path: $path" }
    $node.filename = $path
}
$xml.coverage.sources.source = '/usr/src'
$normalized = foreach ($line in $lcov) {
    if ($line.StartsWith('SF:')) {
        $path = $line.Substring(3).Replace('\', '/')
        if (!$path.StartsWith('frontend/')) { $path = "frontend/$path" }
        if ($path -cnotin $tracked) { throw "Untracked LCOV path: $path" }
        "SF:$path"
    } else {
        $line
    }
}
$out = New-Item -ItemType Directory -Force .venv/sonar-reports
$xml.Save((Join-Path $out.FullName 'coverage.xml'))
$normalized | Set-Content (Join-Path $out.FullName 'lcov.info') -Encoding utf8NoBOM
Write-Output "Mapped $($classes.Count) Python files and $(($normalized -match '^SF:').Count) LCOV files."
