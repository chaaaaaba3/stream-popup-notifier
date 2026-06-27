@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0package_windows.ps1" %*
if errorlevel 1 (
  echo.
  echo Packaging failed. Please check the error above.
  pause
  exit /b 1
)

echo.
pause
exit /b 0
