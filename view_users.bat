@echo off
cd /d "%~dp0"
title Registered Accounts Viewer - SQLite Database
cls

set "PY_EXE=python"
if exist "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" (
    set "PY_EXE=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
) else (
    where py >nul 2>nul
    if not errorlevel 1 set "PY_EXE=py"
)

"%PY_EXE%" view_users.py
echo.
pause
