@echo off
:: Build the standard executable using the existing PyInstaller cache.

echo.
echo =============================================
echo   Building Personal Liberty (Quick Build)
echo =============================================
echo.

cd /d "%~dp0"

:: Check PyInstaller
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo.
echo Building Main GUI (PySide6/Qt)...
pyinstaller --noconfirm PersonalLiberty.spec

if %errorlevel% neq 0 (
    echo [ERROR] Failed to build main app!
    pause
    exit /b 1
)

echo.
echo =============================================
echo   Build Complete!
echo =============================================
echo.
echo Output file:
echo   dist\PersonalLiberty.exe
echo.
echo Now run: build_installer.bat
echo.
pause
