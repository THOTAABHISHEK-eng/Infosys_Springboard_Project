@echo off
cd /d "%~dp0"
title FocusGuard AI Attention Monitor
cls
echo =========================================================================
echo   FOCUSGUARD - AI-POWERED ATTENTION MONITOR ^& COACH
echo   Infosys Springboard Internship 7.0 - Milestone 1
echo =========================================================================
echo.
python main.py %*
pause
