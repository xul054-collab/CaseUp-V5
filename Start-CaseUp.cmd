@echo off
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=%CD%\.venv\Scripts\python.exe"
"%PY%" -c "import duckdb,sqlglot,waitress,flask,requests" >nul 2>&1
if errorlevel 1 (
  "%PY%" -m venv .venv || goto fail
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
  ".venv\Scripts\python.exe" launch.py || goto fail
  exit /b
)
"%PY%" launch.py || goto fail
exit /b
:fail
echo CaseUp requires Python 3.12 and the dependencies in requirements.txt
pause
