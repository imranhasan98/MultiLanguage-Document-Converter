@echo off
setlocal enabledelayedexpansion
title LinguaFlow v2 - Windows Setup
cd /d "%~dp0"

echo ==================================================
echo   LinguaFlow v2.0 - Easy Windows Setup
echo ==================================================
echo.

set "PYTHON_CMD="
where py >nul 2>nul && (
    py -3 --version >nul 2>nul && set "PYTHON_CMD=py -3"
)
if not defined PYTHON_CMD (
    where python >nul 2>nul && (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PYTHON_CMD=python"
    )
)
if not defined PYTHON_CMD (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PYTHON_CMD (
    if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
)

if not defined PYTHON_CMD (
    echo [ERROR] Python 3.10+ was not found on your system.
    echo.
    echo You can install it quickly by running:
    echo   winget install Python.Python.3.12
    echo or download from https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [1/4] Using Python: %PYTHON_CMD%
%PYTHON_CMD% --version

if not exist ".venv\Scripts\python.exe" (
    echo [2/4] Creating virtual environment (.venv)...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Virtual environment (.venv) already exists.
)

echo [3/4] Installing required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed. Check your internet connection.
    pause
    exit /b 1
)

if not exist ".env" (
    echo [4/4] Creating .env configuration file...
    copy /Y ".env.example" ".env" >nul
) else (
    echo [4/4] .env file already exists.
)

echo.
echo ==================================================
echo   Setup complete! Double-click run.bat to start.
echo ==================================================
echo.
if "%1" neq "--quiet" pause
