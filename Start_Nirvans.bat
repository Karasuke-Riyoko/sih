@echo off
title Nirvans - AI Skill Intelligence Platform
echo ============================================================
echo   Starting Nirvans (SIH 2026 - MoSPI DIID)
echo ============================================================
echo.

:: 1. Check/Start Ollama in background if not already running
curl -s http://localhost:11434 >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [*] Starting Ollama local server...
    start /B "" "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" serve >nul 2>&1
    timeout /t 3 /nobreak >nul
)

echo [*] Launching Nirvans Web Platform...
cd /d "C:\Users\Asus\Desktop\nirvans_2\nirvans"

:: 2. Launch browser automatically in 2 seconds
start "" powershell -Command "Start-Sleep -Seconds 2; Start-Process 'http://localhost:5000'"

:: 3. Run Python Server
python run.py

pause
