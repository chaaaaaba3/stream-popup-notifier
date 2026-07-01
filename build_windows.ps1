$ErrorActionPreference = "Stop"

Set-Location -LiteralPath $PSScriptRoot

$debugBuild = $args -contains "debug"
$appName = if ($debugBuild) { "StreamPopupNotifierDebug" } else { "StreamPopupNotifier" }
$windowMode = if ($debugBuild) { "--console" } else { "--windowed" }
$venvDir = Join-Path $PSScriptRoot ".build-venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"

function Test-Python311 {
    param(
        [string]$Command,
        [string[]]$CommandArgs = @()
    )

    try {
        & $Command @CommandArgs -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null
        return $LASTEXITCODE -eq 0
    }
    catch {
        return $false
    }
}

function Invoke-Checked {
    param(
        [string]$Command,
        [string[]]$CommandArgs
    )

    & $Command @CommandArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $Command $($CommandArgs -join ' ')"
    }
}

function Find-Python311 {
    if (Test-Python311 -Command "python") {
        return @{ Command = "python"; Args = @() }
    }
    if (Test-Python311 -Command "py" -CommandArgs @("-3")) {
        return @{ Command = "py"; Args = @("-3") }
    }

    $candidatePaths = @(
        (Join-Path $env:USERPROFILE "anaconda3\python.exe"),
        (Join-Path $env:USERPROFILE "miniconda3\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        "C:\Program Files\Python313\python.exe",
        "C:\Program Files\Python312\python.exe",
        "C:\Program Files\Python311\python.exe"
    )

    foreach ($path in $candidatePaths) {
        if ($path -and (Test-Path -LiteralPath $path) -and (Test-Python311 -Command $path)) {
            return @{ Command = $path; Args = @() }
        }
    }

    return $null
}

Write-Host "Stream Popup Notifier Windows build started..." -ForegroundColor Cyan

$python = Find-Python311
if (-not $python) {
    throw "Python 3.11 or newer was not found. Please install Python and run this again."
}
$pythonCommand = $python.Command
$pythonArgs = $python.Args
Write-Host "Using Python: $pythonCommand $($pythonArgs -join ' ')"

if (Test-Path -LiteralPath $venvPython) {
    if (-not (Test-Python311 -Command $venvPython)) {
        Write-Host "Existing build virtual environment is broken or older than Python 3.11. Recreating it..." -ForegroundColor Yellow
        Remove-Item -LiteralPath $venvDir -Recurse -Force
    }
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Creating build virtual environment..."
    Invoke-Checked -Command $pythonCommand -CommandArgs ($pythonArgs + @("-m", "venv", $venvDir))
}

Write-Host "Checking build dependencies..."
try {
    & $venvPython -c "import customtkinter, pystray, httpx, keyring, PIL, plyer, PyInstaller" *> $null
    $dependenciesReady = $LASTEXITCODE -eq 0
}
catch {
    $dependenciesReady = $false
}
if ($dependenciesReady) {
    Write-Host "Build dependencies are already installed."
}
else {
    Invoke-Checked -Command $venvPython -CommandArgs @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Checked -Command $venvPython -CommandArgs @("-m", "pip", "install", "-r", "requirements-dev.txt")
}

$buildDir = Join-Path $PSScriptRoot "build"
$distAppDir = Join-Path (Join-Path $PSScriptRoot "dist") $appName

if (Test-Path -LiteralPath $buildDir) {
    Remove-Item -LiteralPath $buildDir -Recurse -Force
}
if (Test-Path -LiteralPath $distAppDir) {
    Remove-Item -LiteralPath $distAppDir -Recurse -Force
}

$pyInstallerArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    $windowMode,
    "--name", $appName,
    "--paths", $PSScriptRoot,
    "--collect-data", "customtkinter",
    "--collect-submodules", "keyring.backends",
    "--hidden-import", "plyer.platforms.win.notification"
)

$assetsDir = Join-Path $PSScriptRoot "assets"
if (Test-Path -LiteralPath $assetsDir) {
    $pyInstallerArgs += @("--add-data", "assets;assets")
}

$iconFile = Join-Path $assetsDir "app_icon.ico"
if (Test-Path -LiteralPath $iconFile) {
    $pyInstallerArgs += @("--icon", $iconFile)
}

$pyInstallerArgs += "app\main.py"

Write-Host "Building $appName in onedir mode..."
Invoke-Checked -Command $venvPython -CommandArgs $pyInstallerArgs

$dataDir = Join-Path $distAppDir "data"
$logsDir = Join-Path $distAppDir "logs"
New-Item -ItemType Directory -Force -Path $dataDir, $logsDir | Out-Null
New-Item -ItemType File -Force -Path (Join-Path $logsDir "app.log") | Out-Null

if (Test-Path -LiteralPath $assetsDir) {
    $distAssetsDir = Join-Path $distAppDir "assets"
    if (Test-Path -LiteralPath $distAssetsDir) {
        Remove-Item -LiteralPath $distAssetsDir -Recurse -Force
    }
    Copy-Item -LiteralPath $assetsDir -Destination $distAssetsDir -Recurse -Force
}

$exePath = Join-Path $distAppDir "$appName.exe"
Write-Host ""
Write-Host "Build completed:" -ForegroundColor Green
Write-Host $exePath
Write-Host ""
Write-Host "Distribute the whole dist\$appName folder."
