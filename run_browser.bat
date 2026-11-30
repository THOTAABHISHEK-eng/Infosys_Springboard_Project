@echo off
cd /d "%~dp0"
title Browser Team Mode - Web Dashboard & Extension Sync
cls
echo =========================================================================
echo   RUNNING BROWSER ONLY: WEB DASHBOARD & EXTENSION SYNC
echo   Infosys Springboard Internship 7.0 - Browser Team
echo =========================================================================
echo.
set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_EXE=py"
)
"%PY_EXE%" focus_combine/main.py --mode browser %*
pause
