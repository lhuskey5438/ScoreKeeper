@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required. Install it from python.org or ask your IT team.
  pause
  exit /b 1
)
start "" http://localhost:8080
py -3 server.py
pause
