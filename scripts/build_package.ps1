$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$distRoot = Join-Path $projectRoot "dist"
$packageRoot = Join-Path $distRoot "MttoRobot-0.1.6-internal"
$zipPath = Join-Path $distRoot "MttoRobot-0.1.6-internal.zip"

if (-not $packageRoot.StartsWith($distRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to build outside the project dist directory"
}

if ((Test-Path -LiteralPath $packageRoot) -or (Test-Path -LiteralPath $zipPath)) {
    throw "Package output already exists; choose a new version before rebuilding"
}

New-Item -ItemType Directory -Path (Join-Path $packageRoot "firmware\lib\mtto_robot") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $packageRoot "firmware\tests") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $packageRoot "docs") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $packageRoot "scripts") -Force | Out-Null
Get-ChildItem -LiteralPath (Join-Path $projectRoot "firmware\lib\mtto_robot") -Filter "*.py" | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $packageRoot "firmware\lib\mtto_robot")
}
Get-ChildItem -LiteralPath (Join-Path $projectRoot "firmware\tests") -Filter "*.py" | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $packageRoot "firmware\tests")
}
Get-ChildItem -LiteralPath (Join-Path $projectRoot "docs") -Filter "*.md" |
    Where-Object Name -ne "MOTION_DEBUG_LOG.md" | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $packageRoot "docs")
    }
Copy-Item -LiteralPath (Join-Path $projectRoot "docs\demo-turn-profiles.json") `
    -Destination (Join-Path $packageRoot "docs")
Copy-Item -LiteralPath (Join-Path $projectRoot "firmware\wifi_debug.json.example") `
    -Destination (Join-Path $packageRoot "firmware")
Copy-Item -LiteralPath (Join-Path $projectRoot "scripts\deploy.ps1") `
    -Destination (Join-Path $packageRoot "scripts")
Copy-Item -LiteralPath (Join-Path $projectRoot "firmware\main.py") `
    -Destination (Join-Path $packageRoot "firmware\main.py")
Copy-Item -LiteralPath (Join-Path $projectRoot "README.md") `
    -Destination (Join-Path $packageRoot "README.md")
Copy-Item -LiteralPath (Join-Path $projectRoot "package.json") `
    -Destination (Join-Path $packageRoot "package.json")
Copy-Item -LiteralPath (Join-Path $projectRoot "LICENSE_STATUS.md") `
    -Destination (Join-Path $packageRoot "LICENSE_STATUS.md")

Compress-Archive -Path (Join-Path $packageRoot "*") -DestinationPath $zipPath

Write-Host "Built $zipPath"

