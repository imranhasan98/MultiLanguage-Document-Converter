@echo off
setlocal
title LinguaFlow v2 - Document Translator Server
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo First-time launch detected. Running setup first...
    call setup.bat --quiet
    if errorlevel 1 exit /b 1
)

set "PORT=8000"
set "HOST=127.0.0.1"
for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
    if /i "%%a"=="PORT" set "PORT=%%b"
    if /i "%%a"=="HOST" set "HOST=%%b"
)

echo.
echo ==================================================
echo   Starting LinguaFlow v2.0
echo   URL : http://%HOST%:%PORT%
echo   API : http://%HOST%:%PORT%/docs
echo   Press Ctrl+C to stop the server.
echo ==================================================
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://%HOST%:%PORT%"
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host %HOST% --port %PORT% --reload
pause
