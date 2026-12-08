@echo off
title AEGIS Web Telemetry Dashboard (Streamlit)
cd /d "%~dp0dashboard"
echo =========================================================
echo       AEGIS Threat Assessment Dashboard (Streamlit)
echo =========================================================
echo Starting Streamlit app at http://localhost:8501 ...
set "PY_CMD=python"
if exist "%~dp0.venv\Scripts\python.exe" (
    set "PY_CMD="%~dp0.venv\Scripts\python.exe""
) else (
    python -c "import streamlit" >nul 2>&1
    if errorlevel 1 (
        py -3.14 -c "import streamlit" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=py -3.14"
    )
)
%PY_CMD% -m streamlit run app.py
pause
