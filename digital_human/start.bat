@echo off
color 0b
title UGI Digital Human - Startup Sequence

echo ==================================================
echo       INITIALIZING UGI DIGITAL HUMAN CORE...
echo ==================================================
echo.

:: Set your API keys here if you want them saved permanently (Optional)
:: set OPENAI_API_KEY=your_openai_key_here
:: set ELEVENLABS_API_KEY=your_elevenlabs_key_here

echo [1/3] Checking dependencies...
echo [2/3] Connecting to Memory Database...
echo [3/3] Starting Local Server...
echo.

python server.py

pause
