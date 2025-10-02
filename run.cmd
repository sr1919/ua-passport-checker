@echo off
echo Ukrainian Passport Status Checker
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

REM Check if session ID is provided
if "%1"=="" (
    echo Using default session ID: 1392489
    set SESSION_ID=1392489
) else (
    set SESSION_ID=%1
)

echo Checking status for session ID: %SESSION_ID%
echo.

REM Run the requests-based checker (now in repository root)
python check_passport_status.py %SESSION_ID%

echo.
echo Press any key to exit...
pause >nul
