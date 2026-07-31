@echo off
cd /d "%~dp0"
TITLE UGI AI - Supervisor
echo =======================================================
echo           UGI AI Lite Pro - Watchdog Started
echo =======================================================
echo.
echo Starting the AI Engine in secure mode...
echo Do not close this window if you want crash recovery active.
echo.

:: Check if uv is installed or python is accessible
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    pause
    exit /b
)

:: Run the supervisor
.\venv\Scripts\python.exe ugi_supervisor.py

echo.
echo UGI has shut down cleanly.
pause
