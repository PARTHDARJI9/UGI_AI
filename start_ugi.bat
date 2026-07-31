@echo off
title UGI AI Assistant
echo =========================================
echo    UGI (Ultimate Gujarati Intelligence)
echo             Starting up...
echo =========================================

REM Navigate to the UGI AI directory
cd /d "F:\UGI_AI"

REM Activate any virtual environment if you have one, or just run python
echo [System] Booting up UGI Core...
.\venv\Scripts\python.exe launch_ugi.py

pause
