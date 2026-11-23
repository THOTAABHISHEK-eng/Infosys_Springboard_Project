@echo off
cd /d "%~dp0"
title Unified Attention Engine - Combined (System + Browser)
cls
echo =========================================================================
echo   RUNNING BOTH: UNIFIED ATTENTION ENGINE (SYSTEM + BROWSER)
echo   Infosys Springboard Internship 7.0
echo =========================================================================
echo.
python focus_combine/main.py --mode combined %*
pause
