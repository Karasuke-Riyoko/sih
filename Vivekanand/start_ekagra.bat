@echo off
title EKAGRA Studio Launcher
setlocal
set "PATH=%LOCALAPPDATA%\Programs\nodejs;%PATH%"
echo ======================================================================
echo   EKAGRA - Swami Vivekananda Teaching-to-Reel Generator Studio
echo ======================================================================
echo Launching both Backend (8000) and Frontend (5173)...
cd /d "%~dp0"
python run_studio.py
pause
