@echo off
setlocal
if not exist "%~dp0app\BGGremlin-TTV.exe" (
  echo Keep this launcher beside the complete app folder.
  pause
  exit /b 1
)
start "" /D "%~dp0app" "%~dp0app\BGGremlin-TTV.exe"
