@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0deps;%PYTHONPATH%"
python -B launch.py %*
if errorlevel 1 pause
