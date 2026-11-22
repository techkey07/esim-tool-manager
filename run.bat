@echo off
cd /d "%~dp0"
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" "%~dp0main.py" %*
) else (
    python "%~dp0main.py" %*
)
