@echo off
:: Automated build and installer generation for Personal Liberty
:: Runs the entire process without user interaction

echo.
echo =============================================
echo   Personal Liberty - Automated Build
echo =============================================
echo.

:: Get script directory
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found!
    exit /b 1
)

:: Check PyInstaller
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo.
echo [Step 1/3] Building executable...
:: Use the spec file which includes all modules, assets, voices, and proper excludes
pyinstaller --noconfirm PersonalLiberty.spec

if %errorlevel% neq 0 (
    echo [ERROR] Build failed!
    exit /b 1
)

echo.
echo [Step 2/3] Creating distribution package...
if not exist "dist\PersonalLiberty_Package" mkdir "dist\PersonalLiberty_Package"
copy "dist\PersonalLiberty.exe" "dist\PersonalLiberty_Package\" >nul 2>&1
copy "README.md" "dist\PersonalLiberty_Package\" >nul 2>&1
copy "QUICK_START.md" "dist\PersonalLiberty_Package\" >nul 2>&1
copy "run_as_admin.bat" "dist\PersonalLiberty_Package\" >nul 2>&1
copy "setup_autostart.bat" "dist\PersonalLiberty_Package\" >nul 2>&1
copy "setup_no_uac.bat" "dist\PersonalLiberty_Package\" >nul 2>&1

echo.
echo [Step 3/3] Creating installer with Inno Setup...

call "%SCRIPT_DIR%build_installer.bat"

if %errorlevel% neq 0 (
    echo [ERROR] Installer compilation failed!
    exit /b 1
)

echo.
echo =============================================
echo   Build Complete!
echo =============================================
echo.
echo Executable: dist\PersonalLiberty.exe
echo.
