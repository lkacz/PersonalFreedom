@echo off
setlocal
:: Personal Liberty - Focus Blocker Launcher
:: This script runs the application with Administrator privileges

echo.
echo  ===============================================
echo   Personal Liberty - Focus Blocker
echo   Block distracting websites during focus time
echo  ===============================================
echo.

set "PERSONAL_LIBERTY_LAUNCH_DIR=%~dp0"
if exist "%PERSONAL_LIBERTY_LAUNCH_DIR%PersonalLiberty.exe" (
    powershell -NoProfile -Command "Start-Process -FilePath (Join-Path $env:PERSONAL_LIBERTY_LAUNCH_DIR 'PersonalLiberty.exe') -ArgumentList '--show' -Verb RunAs -ErrorAction Stop"
    exit /b
)

:: Source checkouts launch through the local Python installation.
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

echo Requesting administrator privileges...
powershell -NoProfile -Command "$source = Join-Path $env:PERSONAL_LIBERTY_LAUNCH_DIR 'focus_blocker_qt.py'; Start-Process -FilePath (Get-Command python -ErrorAction Stop).Source -ArgumentList (([char]34) + $source + ([char]34)), '--show' -Verb RunAs -ErrorAction Stop"
exit /b
