@echo off
cd /d "%~dp0"
TITLE Close UGI AI
.\venv\Scripts\python.exe scripts\stop_ugi.py
timeout /t 2 >nul
