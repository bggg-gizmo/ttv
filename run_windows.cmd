@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Project environment not installed.
  echo Run build_windows.cmd first, or install requirements into a Python 3.11 environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" main.py
exit /b %errorlevel%
