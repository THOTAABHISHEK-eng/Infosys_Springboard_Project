@echo off
cd /d "%~dp0"
title Attention Intelligence Launcher - 3 Running Modes
cls

:: Check if command line argument was passed (e.g. start.bat combined, start.bat browser, start.bat system)
if /i "%1"=="combined" goto MODE_COMBINED
if /i "%1"=="1" goto MODE_COMBINED
if /i "%1"=="both" goto MODE_COMBINED
if /i "%1"=="browser" goto MODE_BROWSER
if /i "%1"=="2" goto MODE_BROWSER
if /i "%1"=="system" goto MODE_SYSTEM
if /i "%1"=="3" goto MODE_SYSTEM
if /i "%1"=="stats" goto MODE_STATS
if /i "%1"=="4" goto MODE_STATS
if /i "%1"=="backend" goto MODE_BACKEND
if /i "%1"=="5" goto MODE_BACKEND

echo =========================================================================
echo   SYSTEM-WIDE APPLICATION ^& BROWSER ATTENTION INTELLIGENCE
echo   Infosys Springboard Internship 7.0 - Milestone 2 Combined Project
echo =========================================================================
echo.
echo   [1] RUN BOTH: Combined Unified Engine (System + Browser + Dashboard)
echo       * Full Win32 Desktop App Tracking + Browser Extension Correlation
echo       * Embedded Web Server at http://127.0.0.1:5500/ (Auto-opens in browser)
echo       * Continuous Focus Score, Pomodoro Sprints ^& Tiered Audio Alerts
echo       * Live Terminal Console Dashboard streaming continuous values
echo.
echo   [2] RUN BROWSER ONLY: Web Dashboard ^& Extension Sync (Browser Team)
echo       * Dedicated to Browser Tracking (Tabs, URLs, Domains, in-tab dwell)
echo       * Web Analytics Dashboard at http://127.0.0.1:5500/
echo       * Real-time sync with Chrome/Edge/Brave Extension
echo.
echo   [3] RUN SYSTEM ONLY: Desktop FocusGuard Monitor (System Team)
echo       * Dedicated to Desktop Tracking (VS Code, Spotify, Terminal, Word)
echo       * Pure Win32 API process tracking + pynput hardware idle detector
echo       * Standalone terminal focus scoring and AI coaching report
echo.
echo   [4] VIEW LIFETIME HISTORICAL ANALYTICS (--stats)
echo.
echo   [5] RUN FASTAPI + SQLITE + ML BACKEND SERVER (Port 8000)
echo       * REST API, WebSockets (/ws/telemetry), SQLite (attention_system.db)
echo       * Scikit-Learn K-Means Clustering and Analytics Endpoints
echo.
echo =========================================================================
echo   Choose (1-5) or press Enter to auto-run Option [1] in 5 seconds...
echo =========================================================================

:: Detect best Python binary
set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_EXE=py"
)

choice /c 12345 /t 5 /d 1 /n /m "Select Mode (1=Both, 2=Browser, 3=System, 4=Stats, 5=Backend): "
set MCHOICE=%errorlevel%

if "%MCHOICE%"=="2" goto MODE_BROWSER
if "%MCHOICE%"=="3" goto MODE_SYSTEM
if "%MCHOICE%"=="4" goto MODE_STATS
if "%MCHOICE%"=="5" goto MODE_BACKEND

:MODE_COMBINED
echo.
echo Launching COMBINED MODE (System + Browser)...
"%PY_EXE%" focus_combine/main.py --mode combined
exit /b 0

:MODE_BROWSER
echo.
echo Launching BROWSER ONLY MODE...
"%PY_EXE%" focus_combine/main.py --mode browser
exit /b 0

:MODE_SYSTEM
echo.
echo Launching SYSTEM ONLY MODE...
"%PY_EXE%" focus_combine/main.py --mode system
exit /b 0

:MODE_STATS
echo.
"%PY_EXE%" focus_combine/main.py --stats
echo.
pause
exit /b 0

:MODE_BACKEND
echo.
echo Launching FASTAPI + SQLITE + ML BACKEND SERVER...
call backend\run_backend.bat
exit /b 0
