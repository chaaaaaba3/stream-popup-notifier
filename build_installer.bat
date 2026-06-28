@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "APP_EXE=%~dp0dist\StreamPopupNotifier\StreamPopupNotifier.exe"
set "ISS_FILE=%~dp0installer\StreamPopupNotifier.iss"
set "ISCC="

echo Stream Popup Notifier installer build started...

if not exist "%APP_EXE%" (
  echo.
  echo dist\StreamPopupNotifier\StreamPopupNotifier.exe was not found.
  echo Running build_windows.bat first...
  call "%~dp0build_windows.bat"
  if errorlevel 1 (
    echo.
    echo Windows build failed. Installer build stopped.
    pause
    exit /b 1
  )
)

where ISCC.exe >nul 2>nul
if not errorlevel 1 (
  for /f "delims=" %%I in ('where ISCC.exe') do (
    if not defined ISCC set "ISCC=%%I"
  )
)

if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if not defined ISCC (
  echo.
  echo Inno Setup 6 was not found.
  echo Please install Inno Setup 6, then run this file again.
  echo Download: https://jrsoftware.org/isinfo.php
  pause
  exit /b 1
)

if not exist "%ISS_FILE%" (
  echo.
  echo Installer script was not found:
  echo %ISS_FILE%
  pause
  exit /b 1
)

echo Using Inno Setup compiler:
echo %ISCC%
echo.

"%ISCC%" "%ISS_FILE%"
if errorlevel 1 (
  echo.
  echo Installer build failed. Please check the error above.
  pause
  exit /b 1
)

echo.
echo Installer build completed:
echo release\StreamPopupNotifier_v0.7.0_setup_windows.exe
echo.
pause
exit /b 0
