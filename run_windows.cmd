@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src;%CD%;%PYTHONPATH%"
title BG Gremlin Group - TTV Voice and Character Actor Studio

echo.
echo  BG GREMLIN GROUP / TTV
echo  ================================================
echo  Voiceover + Character Actor Studio
echo  Windows x64 / CPU only / no GPU required
echo.
echo  Source launcher: no EXE compilation required.
echo  First launch installs baseline CPU packages and
echo  any missing voice models and real neural avatar models.
echo  Existing local voice assets will be reused.
echo  Setup verifies CPU engines before reporting ready.
echo.

set "TTV_ENV_PY=%CD%\.venv\Scripts\python.exe"
if exist "%TTV_ENV_PY%" (
  "%TTV_ENV_PY%" -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
  if errorlevel 1 (
    echo ERROR: Existing .venv is not Python 3.11 x64.
    echo The existing environment was NOT removed or replaced.
    echo Use a compatible Python 3.11 environment before running TTV.
    goto launcher_error
  )
  goto check_runtime
)

echo No project .venv found. Looking for Python 3.11 x64...
if defined PYTHON_EXE (
  if not exist "%PYTHON_EXE%" (
    echo ERROR: PYTHON_EXE does not exist: %PYTHON_EXE%
    goto launcher_error
  )
  "%PYTHON_EXE%" -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
  if errorlevel 1 (
    echo ERROR: PYTHON_EXE must point to Python 3.11 x64.
    goto launcher_error
  )
  goto create_environment
)

set "PYTHON_EXE="
py -3.11 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%P in ('py -3.11 -c "import sys; print(sys.executable)"') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto create_environment

python -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%P in ('python -c "import sys; print(sys.executable)"') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto create_environment

for %%D in ("%LOCALAPPDATA%\Programs\Python\Python311\python.exe" "%ProgramFiles%\Python311\python.exe" "%LOCALAPPDATA%\Microsoft\WindowsApps\python3.11.exe") do (
  if exist "%%~D" (
    "%%~D" -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=%%~D"
  )
)
if defined PYTHON_EXE goto create_environment

echo.
echo Python 3.11 x64 is required to start TTV from source.
echo No Python was found in the configured or common locations.
echo.
choice /C YN /N /M "Install Python 3.11 for this account using winget? [Y/N] "
if errorlevel 2 (
  echo Install Python 3.11 x64 from https://www.python.org/downloads/
  echo Or set PYTHON_EXE to your existing Python 3.11 x64 python.exe.
  goto launcher_error
)
where winget >nul 2>&1
if errorlevel 1 (
  echo ERROR: winget is unavailable. Install Python 3.11 x64 manually.
  goto launcher_error
)
winget install --id Python.Python.3.11 --exact --scope user --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
  echo ERROR: Python installation failed.
  goto launcher_error
)
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
  set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
) else (
  echo Python installation completed; reopen CMD and run this launcher again.
  goto launcher_error
)

:create_environment
echo.
echo Creating local Python environment with %PYTHON_EXE%
"%PYTHON_EXE%" -m venv ".venv"
if errorlevel 1 (
  echo ERROR: Could not create the project-local .venv.
  goto launcher_error
)

:check_runtime
"%TTV_ENV_PY%" -c "import importlib.util; assert all(importlib.util.find_spec(m) is not None for m in ('PySide6','kokoro_onnx','piper','onnxruntime','numpy','soundfile','imageio_ffmpeg','PIL'))" >nul 2>&1
if not errorlevel 1 goto source_selftest

echo.
echo Installing missing baseline CPU packages into .venv...
echo This does NOT compile an EXE or install large optional cloning models.
"%TTV_ENV_PY%" -m ensurepip --upgrade
if errorlevel 1 (
  echo ERROR: Could not prepare pip in the project environment.
  goto launcher_error
)
"%TTV_ENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo ERROR: Baseline dependency installation failed.
  echo The existing files and environment have not been deleted.
  goto launcher_error
)

:source_selftest
echo.
if exist ".venv\.ttv-source-selftest-v4" goto prepare_voices
echo Running one-time local regression checks before downloading large voice models...
echo This checks audio conversion and the two integrated TTV editors.
"%TTV_ENV_PY%" -m unittest discover -s tests -v
if errorlevel 1 (
  echo.
  echo WARNING: One or more source regression tests failed.
  echo Check the messages above. TTV will still attempt to start.
  echo The test suite will retry on the next launch.
) else (
  >".venv\.ttv-source-selftest-v4" echo Source checks passed
)

:prepare_voices
echo.
echo Checking the current user's existing voice library and preparing CPU engines...
echo The first setup may download missing models and isolated CPU runtimes.
echo Voice folders and source checkouts are never deleted or overwritten.
if /I "%TTV_SKIP_VOICE_BOOTSTRAP%"=="1" (
  echo Automatic voice setup skipped because TTV_SKIP_VOICE_BOOTSTRAP=1.
  goto launch
)
if defined TTV_VOICE_SOURCE (
  "%TTV_ENV_PY%" -m ttv.voice.bootstrap_voices --source "%TTV_VOICE_SOURCE%"
) else (
  "%TTV_ENV_PY%" -m ttv.voice.bootstrap_voices
)
if errorlevel 1 (
  echo.
  echo WARNING: Some voice components could not be set up automatically.
  echo Launching TTV with available voices; rerun this CMD to retry missing ones.
)

:launch
echo.
echo Launching the integrated TTV Voiceover and Character Actor Studio...
"%TTV_ENV_PY%" main.py
set "TTV_EXIT_CODE=%ERRORLEVEL%"
if not "%TTV_EXIT_CODE%"=="0" (
  echo.
  echo TTV exited with error code %TTV_EXIT_CODE%.
  echo Press any key to close after reviewing the output.
  pause >nul
)
exit /b %TTV_EXIT_CODE%

:launcher_error
echo.
echo TTV could not finish its setup. The existing voice files were not removed.
echo Review the error above, then press any key to close this window.
pause >nul
exit /b 1
