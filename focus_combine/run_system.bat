@echo off
cd /d "%~dp0"
title System Team Mode - FocusGuard Desktop Monitor
cls
python main.py --mode system %*
pause
