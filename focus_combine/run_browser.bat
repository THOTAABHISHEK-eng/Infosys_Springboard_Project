@echo off
cd /d "%~dp0"
title Browser Team Mode - Web Dashboard & Extension Sync
cls
python main.py --mode browser %*
pause
