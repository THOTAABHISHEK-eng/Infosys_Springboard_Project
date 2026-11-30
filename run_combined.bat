@echo off
cd /d "%~dp0"
title Unified Attention Engine - Combined (System + Browser)
cls
echo =========================================================================
echo   RUNNING BOTH: UNIFIED ATTENTION ENGINE (SYSTEM + BROWSER)
echo   Infosys Springboard Internship 7.0
echo =========================================================================
echo.
set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_EXE=py"
)
"%PY_EXE%" focus_combine/main.py --mode combined %*
pause
