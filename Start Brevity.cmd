@echo off
setlocal
title Brevity
if exist "%~dp0runtime\python.exe" goto bundled
where py >nul 2>&1
if not errorlevel 1 goto system
echo Python 3.10 or newer is required to run Brevity from source.
echo Download the portable Windows release to use the included Python runtime.
pause
exit /b 1
:bundled
set "BREVITY_PORTABLE=1"
"%~dp0runtime\python.exe" "%~dp0desktop.py"
goto done
:system
py -3 "%~dp0desktop.py"
:done
if errorlevel 1 pause
