@echo off
rem Purpose: run pytest from the project root from any folder without PowerShell execution-policy issues.
rem Usage: double-click this file, or run "path\to\run-tests.cmd" tests\test_workload.py -q
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found at "%CD%\.venv\Scripts\python.exe".
    echo Create it using the setup commands in README section 5.2.
    exit /b 1
)

".venv\Scripts\python.exe" -m pytest %*
exit /b %ERRORLEVEL%
