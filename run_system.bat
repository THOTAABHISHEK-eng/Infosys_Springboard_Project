@echo off
cd /d "%~dp0"
title System Team Mode - FocusGuard Desktop Monitor
cls
echo =========================================================================
echo   RUNNING SYSTEM ONLY: DESKTOP FOCUSGUARD (WIN32 + HARDWARE IDLE)
echo   Infosys Springboard Internship 7.0 - System Team (Akhilesh Joshi)
echo =========================================================================
echo.
set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_EXE=py"
)
"%PY_EXE%" focus_combine/main.py --mode system %*
pause
