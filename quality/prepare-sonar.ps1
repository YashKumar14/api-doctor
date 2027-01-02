# Run from the repository root. No arguments keeps the local Docker mapping.
param(
    [string]$InputRoot,
    [string]$OutputRoot = '.venv/sonar-reports'
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$tracked = git ls-files -- backend demo-api frontend
if ($InputRoot) {
    $xmlPath = Join-Path $InputRoot 'coverage.xml'
    $lcovPath = Join-Path $InputRoot 'frontend/coverage/lcov.info'
    $source = $PWD.Path
} else {
    $xmlPath = '.venv/coverage.xml'
    $lcovPath = 'frontend/node_modules/.coverage/lcov.info'
    $source = '/usr/src'
}
$xml = [xml](Get-Content -Raw -LiteralPath $xmlPath)
$lcov = Get-Content -LiteralPath $lcovPath
$classes = $xml.SelectNodes('//class')
if (!$classes.Count -or !$xml.SelectSingleNode('//class/lines/line') -or
    !($lcov -match '^SF:') -or !($lcov -match '^DA:[0-9]+,[0-9]+')) {
    throw 'Missing line coverage'
}

# pytest-cov strips each --cov root. Combined local XML already uses repo paths.
$roots = $xml.SelectNodes('/coverage/sources/source')
if (!$roots.Count) { throw 'Missing Python coverage roots' }
$prefixes = foreach ($root in $roots) {
    $leaf = $root.InnerText.Replace('\', '/').TrimEnd('/').Split('/')[-1]
    if ($leaf -cin 'backend', 'demo-api') { "$leaf/" } else { '' }
}
foreach ($node in $classes) {
    $path = $node.filename.Replace('\', '/')
    $matchesOnDisk = @(foreach ($prefix in $prefixes) {
        $candidate = "$prefix$path"
        if ($candidate -cmatch '^(backend|demo-api)/.+\.py$' -and $candidate -cin $tracked) {
            $candidate
        }
    })
    if (!$matchesOnDisk.Count) { throw 'Untracked Python coverage path' }
    if ($matchesOnDisk.Count -gt 1) { throw 'Ambiguous Python coverage path' }
    $node.filename = $matchesOnDisk[0]
}
$sources = $xml.SelectSingleNode('/coverage/sources')
$sources.RemoveAll()
$sources.AppendChild($xml.CreateElement('source')).InnerText = $source
$normalized = foreach ($line in $lcov) {
    if ($line.StartsWith('SF:')) {
        $path = $line.Substring(3).Replace('\', '/')
        if (!$path.StartsWith('frontend/')) { $path = "frontend/$path" }
        if ($path -cnotin $tracked) { throw 'Untracked LCOV path' }
        "SF:$path"
    } else {
        $line
    }
}
$out = New-Item -ItemType Directory -Force $OutputRoot
$xml.Save((Join-Path $out.FullName 'coverage.xml'))
$normalized | Set-Content (Join-Path $out.FullName 'lcov.info') -Encoding utf8NoBOM
Write-Output "Mapped $($classes.Count) Python files and $(($normalized -match '^SF:').Count) LCOV files."
