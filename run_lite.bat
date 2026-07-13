@echo off
REM Fire Detection System - Lightweight Windows Startup (Mock/Demo Mode)
REM Skips torch, ultralytics - runs mock sensors and simulated YOLO only

echo.
echo =========================================
echo Fire Detection System - LITE Mode
echo (Mock sensors + Simulated YOLO)
echo =========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

REM Use existing venv if available
set VENV_DIR=venv
if exist ".venv\Scripts\activate.bat" set VENV_DIR=.venv
if exist "venv\Scripts\activate.bat" set VENV_DIR=venv

if exist "%VENV_DIR%\Scripts\activate.bat" (
    echo [1/3] Activating existing virtual environment: %VENV_DIR%
    call %VENV_DIR%\Scripts\activate.bat
) else (
    echo [1/3] Creating new virtual environment...
    python -m venv venv
    set VENV_DIR=venv
    call venv\Scripts\activate.bat
)

echo [2/3] Installing lightweight dependencies (Flask + OpenCV only)...
pip install Flask==2.3.3 Flask-CORS==4.0.0 numpy opencv-python-headless python-dotenv --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [3/3] Starting Flask server in LITE (Mock) mode...
echo.
echo =========================================
echo Server starting at http://localhost:5000
echo Open browser and go to: http://localhost:5000
echo Running in MOCK/DEMO mode (no real camera)
echo Press Ctrl+C to stop
echo =========================================
echo.

set PYTHONPATH=%CD%
python backend/app.py

pause
