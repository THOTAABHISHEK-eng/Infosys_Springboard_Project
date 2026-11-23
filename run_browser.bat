@echo off
cd /d "%~dp0"
title Browser Team Mode - Web Dashboard & Extension Sync
cls
echo =========================================================================
echo   RUNNING BROWSER ONLY: WEB DASHBOARD & EXTENSION SYNC
echo   Infosys Springboard Internship 7.0 - Browser Team
echo =========================================================================
echo.
python focus_combine/main.py --mode browser %*
pause
