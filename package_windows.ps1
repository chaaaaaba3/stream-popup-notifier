$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot

$version = "v0.8.0"
$appName = "StreamPopupNotifier"
$sourceDir = Join-Path (Join-Path $PSScriptRoot "dist") $appName
$exePath = Join-Path $sourceDir "$appName.exe"
$releaseDir = Join-Path $PSScriptRoot "release"
$stageRoot = Join-Path $releaseDir "_package"
$stageAppDir = Join-Path $stageRoot $appName
$zipPath = Join-Path $releaseDir "StreamPopupNotifier_${version}_windows.zip"

if (-not (Test-Path -LiteralPath $exePath)) {
    throw "dist\$appName\$appName.exe was not found. Run build_windows.bat first."
}

Write-Host "Preparing release package..." -ForegroundColor Cyan

if (Test-Path -LiteralPath $stageRoot) {
    Remove-Item -LiteralPath $stageRoot -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $stageRoot | Out-Null
Copy-Item -LiteralPath $sourceDir -Destination $stageAppDir -Recurse -Force

foreach ($name in @("__pycache__", ".venv", ".build-venv", "build")) {
    Get-ChildItem -LiteralPath $stageAppDir -Recurse -Force -Directory -Filter $name -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Recurse -Force
        }
}

foreach ($name in @("data", "logs")) {
    $path = Join-Path $stageAppDir $name
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Recurse -Force
    }
}

foreach ($pattern in @("*.broken", "*.tmp")) {
    Get-ChildItem -LiteralPath $stageAppDir -Recurse -Force -File -Filter $pattern -ErrorAction SilentlyContinue |
        ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force
        }
}

if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}
New-Item -ItemType Directory -Force -Path $releaseDir | Out-Null
Compress-Archive -LiteralPath $stageAppDir -DestinationPath $zipPath -Force
Remove-Item -LiteralPath $stageRoot -Recurse -Force

Write-Host "Package completed:" -ForegroundColor Green
Write-Host $zipPath
Write-Host "Extract the zip and run StreamPopupNotifier\StreamPopupNotifier.exe."
