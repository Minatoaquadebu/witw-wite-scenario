@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0deps;%PYTHONPATH%"
python -B combined_patch.py apply --pid %1
if errorlevel 1 exit /b %errorlevel%
python -B resume_after_game_load.py %1 43F %2 %3 --versioned %4 %5 %6 %7 %8 %9
