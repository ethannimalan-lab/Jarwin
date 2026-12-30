@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto failure
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --only-binary=:all: -r requirements.txt || goto failure
"%PY%" -m pip check || goto failure
"%PY%" setup_model.py || goto failure
echo Ready. Launch run.bat
exit /b 0
:failure
echo Setup failed.
pause
exit /b 1
