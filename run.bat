@echo off
REM Fire Detection System - Windows Startup Script

echo.
echo =========================================
echo Fire Detection System - Windows Startup
echo =========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

echo [1/4] Checking virtual environment...
set VENV_DIR=venv
if exist ".venv" set VENV_DIR=.venv

if not exist "%VENV_DIR%" (
    echo Creating virtual environment...
    python -m venv venv
    set VENV_DIR=venv
)

echo [2/4] Activating virtual environment...
call %VENV_DIR%\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo [3/4] Installing dependencies...
pip install -r requirements_win.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [4/4] Starting Flask server...
echo.
echo =========================================
echo Server starting at http://localhost:5000
echo Open browser and navigate to above URL
echo Press Ctrl+C to stop the server
echo =========================================
echo.

set PYTHONPATH=%CD%
python backend/app.py

pause
