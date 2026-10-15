@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
title BG Gremlin Group - TTV Windows Build

echo.
echo  BG GREMLIN GROUP  /  TTV
echo  ==========================================
echo  CPU-only Windows build - Python 3.11 x64
echo.

if defined PYTHON_EXE (
  if exist "%PYTHON_EXE%" (
    "%PYTHON_EXE%" -c "import sys; assert sys.version_info[:2] == (3,11) and sys.maxsize > 2**32" >nul 2>&1
    if not errorlevel 1 goto have_python
  )
  echo ERROR: PYTHON_EXE is set but does not exist: %PYTHON_EXE%
  exit /b 1
)

set "PYTHON_EXE="
py -3.11 -c "import sys; assert sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%P in ('py -3.11 -c "import sys; print(sys.executable)"') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto have_python

python -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%P in ('python -c "import sys; print(sys.executable)"') do set "PYTHON_EXE=%%P"
)
if defined PYTHON_EXE goto have_python

for %%D in ("%LOCALAPPDATA%\Programs\Python\Python311\python.exe" "%ProgramFiles%\Python311\python.exe" "%ProgramFiles%\Python311\python.exe" "%LOCALAPPDATA%\Microsoft\WindowsApps\python3.11.exe") do (
  if exist "%%~D" (
    "%%~D" -c "import sys; assert sys.version_info[:2] == (3, 11) and sys.maxsize > 2**32" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=%%~D"
  )
)
if defined PYTHON_EXE goto have_python

echo Python 3.11 64-bit is required to BUILD the EXE ^(not to RUN it^).
echo It is not available through the launcher, PATH, or common locations.
echo.
choice /C YN /N /M "Install Python 3.11 for this Windows account with winget? [Y/N] "
if errorlevel 2 (
  echo Download Python 3.11 x64 from https://www.python.org/downloads/
  echo Or set PYTHON_EXE to an existing Python 3.11 x64 python.exe.
  exit /b 1
)
where winget >nul 2>&1
if errorlevel 1 (
  echo winget unavailable. Install Python 3.11 x64 or set PYTHON_EXE.
  exit /b 1
)
winget install --id Python.Python.3.11 --exact --scope user --accept-package-agreements --accept-source-agreements
if errorlevel 1 exit /b 1
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
  set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
) else (
  echo Python installed. Reopen this CMD window and rerun build_windows.cmd.
  exit /b 1
)

:have_python
echo Using Python: %PYTHON_EXE%
if not exist ".venv\Scripts\python.exe" (
  "%PYTHON_EXE%" -m venv .venv
  if errorlevel 1 exit /b 1
)

echo.
echo Checking/installing Python dependencies in .venv ...
".venv\Scripts\python.exe" -m ensurepip --upgrade
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --upgrade pip
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 exit /b 1
echo.
echo Creating BG Gremlin Windows icon...
".venv\Scripts\python.exe" build_icon.py
if errorlevel 1 exit /b 1
echo.
echo Running core tests...
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
echo.
echo Preparing ALL voice models to embed inside the EXE...
echo Source folder: %USERPROFILE%\Desktop\TextToVoice\voices
if defined TTV_VOICE_SOURCE (
  ".venv\Scripts\python.exe" bundle_models.py --source "%TTV_VOICE_SOURCE%"
) else (
  ".venv\Scripts\python.exe" bundle_models.py
)
if errorlevel 1 (
  echo ERROR: Some voice models could not be embedded. Build stopped.
  exit /b 1
)
echo.
echo Running end-to-end CPU audio checks (Kokoro, Piper, WAV and MP3)...
".venv\Scripts\python.exe" smoke_audio.py
if errorlevel 1 (
  echo ERROR: Voice synthesis verification failed. Build stopped.
  exit /b 1
)
echo.
echo Building self-contained EXE with all included voice models...
echo First launch may take longer as bundled models are extracted...

set "ICON_ARGS="
if exist "assets\app.ico" set "ICON_ARGS=--icon=assets\app.ico"
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed ^
 --name "BGGremlin-TTV" ^
 --add-data "assets;assets" ^
 --add-data "bundle\voices;voices" ^
 --add-data "optional_worker.py;." ^
 --collect-all "espeakng_loader" ^
 --collect-all "piper" ^
 --collect-all "kokoro_onnx" ^
 --collect-all "imageio_ffmpeg" ^
 --collect-all "soundfile" ^
 --collect-all "onnxruntime" ^
 %ICON_ARGS% main.py
if errorlevel 1 (
  echo.
  echo ERROR: PyInstaller failed - check the log above.
  exit /b 1
)
if not exist "dist\BGGremlin-TTV.exe" exit /b 1
echo.
echo BUILD COMPLETE: %CD%\dist\BGGremlin-TTV.exe
echo Python, FFmpeg and TTS runtime dependencies are bundled.
echo All listed voices are already embedded and usable OFFLINE.
echo You can optionally use the configurable external voice folder for extra models.
echo.
exit /b 0
