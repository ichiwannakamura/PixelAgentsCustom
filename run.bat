@echo off
cd /d "%~dp0"
python main.py 2> error.log
if errorlevel 1 (
    type error.log
    pause
)
