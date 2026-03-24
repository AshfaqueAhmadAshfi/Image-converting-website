@echo off
TITLE Image Convert Pro - Launcher
echo ==========================================
echo    IMAGE CONVERT PRO - STARTING SERVICES
echo ==========================================
echo.

:: Start Backend
echo [1/2] Launching Python Backend...
start "ICP Backend" cmd /k "cd /d %~dp0 && .venv\Scripts\python.exe app.py"

:: Start Frontend
echo [2/2] Launching Frontend Server...
start "ICP Frontend" cmd /k "cd /d %~dp0 && python -m http.server 3000"

echo.
echo ==========================================
echo    ALL SERVICES STARTED!
echo    Website: http://localhost:3000
echo    Backend: http://localhost:5000
echo ==========================================
echo.
echo Close this window to stop the launcher.
pause
