@echo off
cd /d "%~dp0"
title System Team Mode - FocusGuard Desktop Monitor
cls
echo =========================================================================
echo   RUNNING SYSTEM ONLY: DESKTOP FOCUSGUARD (WIN32 + HARDWARE IDLE)
echo   Infosys Springboard Internship 7.0 - System Team (Akhilesh Joshi)
echo =========================================================================
echo.
python focus_combine/main.py --mode system %*
pause
