param(
    [string]$Port = "COM12"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$firmware = Join-Path $projectRoot "firmware"

Write-Host "Deploying MttoRobot to $Port"
mpremote connect $Port resume fs cp -r `
    (Join-Path $firmware "lib\mtto_robot") ":lib/mtto_robot"
mpremote connect $Port resume fs cp (Join-Path $firmware "main.py") ":main.py"

try {
    mpremote connect $Port resume fs mkdir ":mtto_tests"
} catch {
    Write-Host "mtto_tests already exists"
}

Get-ChildItem -LiteralPath (Join-Path $firmware "tests") -Filter "*.py" | ForEach-Object {
    mpremote connect $Port resume fs cp $_.FullName (":mtto_tests/" + $_.Name)
    Start-Sleep -Milliseconds 300
}

Write-Host "Deploy complete. No movement test was started."

