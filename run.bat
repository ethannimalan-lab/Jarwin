@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
if not exist hand_landmarker.task goto missing
".venv\Scripts\python.exe" -u main.py %*
if errorlevel 1 goto failure
exit /b 0
:missing
echo Run setup.bat first.
:failure
pause
exit /b 1
