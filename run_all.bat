@echo off
setlocal
title IoT Lab - Full Project Runner
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv-win\Scripts\python.exe"

if not exist "%VENV_PY%" (
    echo [Setup] Creating Windows virtual environment...
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -m venv "%~dp0.venv-win"
    ) else (
        python -m venv "%~dp0.venv-win"
    )
    if errorlevel 1 (
        echo [ERROR] Python 3 is required to run this project.
        pause
        exit /b 1
    )
    echo [Setup] Installing dependencies from requirements.txt...
    "%~dp0.venv-win\Scripts\pip.exe" install -r "%~dp0requirements.txt"
)

"%VENV_PY%" -u "%~dp0tools\run_all_runner.py"
echo.
pause
