@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHON_CMD=python"
set "VENV_PY=.venv\Scripts\python.exe"
call :CheckPython python
if errorlevel 1 (
  call :CheckPython py -3
  if errorlevel 1 (
    echo Python 3.11以上が見つかりませんでした。
    echo Pythonをインストールしてから、もう一度 start_app.bat を実行してください。
    pause
    exit /b 1
  )
  set "PYTHON_CMD=py -3"
)

if exist "%VENV_PY%" (
  call :CheckPython "%VENV_PY%"
  if errorlevel 1 (
    echo 既存の仮想環境が壊れているか、Python 3.11未満のため作り直します...
    call :RemoveVenv
    if errorlevel 1 exit /b 1
  )
)

if not exist "%VENV_PY%" (
  echo 初回セットアップ: 仮想環境を作成しています...
  %PYTHON_CMD% -m venv .venv
  if errorlevel 1 (
    echo 仮想環境の作成に失敗しました。
    pause
    exit /b 1
  )
)

"%VENV_PY%" -c "import customtkinter, pystray, httpx, keyring, PIL, plyer" >nul 2>nul
if errorlevel 1 (
  echo 初回セットアップ: 必要なライブラリをインストールしています...
  "%VENV_PY%" -m pip install --upgrade pip
  if errorlevel 1 (
    echo pipの更新に失敗しました。
    pause
    exit /b 1
  )
  "%VENV_PY%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo ライブラリのインストールに失敗しました。
    pause
    exit /b 1
  )
)

echo Stream Popup Notifierを起動しています...
if exist ".venv\Scripts\pythonw.exe" (
  start "Stream Popup Notifier" /D "%CD%" ".venv\Scripts\pythonw.exe" -m app.main
) else (
  start "Stream Popup Notifier" /D "%CD%" ".venv\Scripts\python.exe" -m app.main
)
exit /b 0

:CheckPython
%* -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
exit /b %errorlevel%

:RemoveVenv
if exist ".venv" (
  rmdir /s /q ".venv" >nul 2>nul
)
if exist ".venv" (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Remove-Item -LiteralPath '.venv' -Recurse -Force" >nul 2>nul
)
if exist ".venv" (
  echo .venv を削除できませんでした。
  echo Stream Popup Notifierや開いているターミナルを閉じてから、もう一度実行してください。
  pause
  exit /b 1
)
exit /b 0
