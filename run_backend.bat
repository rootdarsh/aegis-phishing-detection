@echo off
title AEGIS Backend API (FastAPI)
cd /d "%~dp0backend"
echo =========================================================
echo       AEGIS Phishing Detection System - Backend API
echo =========================================================
echo Starting FastAPI server at http://127.0.0.1:8000 ...
set "PY_CMD=python"
if exist "%~dp0.venv\Scripts\python.exe" (
    set "PY_CMD="%~dp0.venv\Scripts\python.exe""
) else (
    python -c "import uvicorn, fastapi" >nul 2>&1
    if errorlevel 1 (
        py -3.14 -c "import uvicorn, fastapi" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=py -3.14"
    )
)
%PY_CMD% -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause
