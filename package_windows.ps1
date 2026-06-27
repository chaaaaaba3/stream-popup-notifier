$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot

$version = "v0.5.1"
$appName = "StreamPopupNotifier"
$sourceDir = Join-Path (Join-Path $PSScriptRoot "dist") $appName
$exePath = Join-Path $sourceDir "$appName.exe"
$releaseDir = Join-Path $PSScriptRoot "release"
$stageRoot = Join-Path $releaseDir "_package"
$stageAppDir = Join-Path $stageRoot $appName
$zipPath = Join-Path $releaseDir "StreamPopupNotifier_${version}_windows.zip"
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

function Write-Utf8NoBom {
    param(
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][AllowEmptyString()][string]$Value
    )
    [System.IO.File]::WriteAllText($Path, $Value, $script:utf8NoBom)
}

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

$dataDir = Join-Path $stageAppDir "data"
$logsDir = Join-Path $stageAppDir "logs"
New-Item -ItemType Directory -Force -Path $dataDir, $logsDir | Out-Null

$defaultConfig = [ordered]@{
    check_interval_seconds = 60
    notifications_paused = $false
    notification_sound_enabled = $false
    notification_sound_file = "assets/notification.wav"
    first_run = $true
    kick = [ordered]@{
        api_base_url = "https://api.kick.com/public/v1"
        token_url = "https://id.kick.com/oauth/token"
        service_name = "stream-popup-notifier"
        client_id_key = "kick_client_id"
        client_secret_key = "kick_client_secret"
    }
    youtube = [ordered]@{
        api_base_url = "https://www.googleapis.com/youtube/v3"
        service_name = "stream-popup-notifier"
        api_key_key = "youtube_api_key"
        api_key_saved = $false
    }
    twitcasting = [ordered]@{
        api_base_url = "https://apiv2.twitcasting.tv"
        service_name = "stream-popup-notifier"
        access_token_key = "twitcasting_access_token"
        access_token_saved = $false
    }
}

Write-Utf8NoBom -Path (Join-Path $dataDir "config.json") -Value (($defaultConfig | ConvertTo-Json -Depth 10) + [Environment]::NewLine)
Write-Utf8NoBom -Path (Join-Path $dataDir "streamers.json") -Value "{`n  `"streamers`": []`n}`n"
Write-Utf8NoBom -Path (Join-Path $dataDir "state.json") -Value "{`n  `"last_notified`": {}`n}`n"
Write-Utf8NoBom -Path (Join-Path $logsDir "app.log") -Value ""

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
