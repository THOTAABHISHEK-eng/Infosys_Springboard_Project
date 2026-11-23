@echo off
cd /d "%~dp0"
title Unified Attention Engine - Combined (System + Browser)
cls
python main.py --mode combined %*
pause
