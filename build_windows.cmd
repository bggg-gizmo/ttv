@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src;%CD%;%PYTHONPATH%"
title BG Gremlin Group - TTV Windows Build
if /I "%~1"=="--reuse-runtime" goto reuse_runtime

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
echo Installing optional CPU inference engines in the BUILD environment...
echo This is a large, one-time download. The finished EXE will not download anything.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --no-deps https://github.com/resemble-ai/chatterbox/archive/5de7a54aa4e5e2baadb0182dde554908b48b85c2.zip
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-full.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check resemble-perth==1.0.1
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -c "import inspect,torch,torchaudio,chatterbox.tts_turbo,perth; assert not torch.cuda.is_available(); assert 'nano' in inspect.signature(chatterbox.tts_turbo.ChatterboxTurboTTS.from_local).parameters; assert callable(perth.PerthImplicitWatermarker)"
if errorlevel 1 (
  echo ERROR: Full CPU inference packages were not installed correctly.
  exit /b 1
)
echo.
echo Creating BG Gremlin Windows icon...
".venv\Scripts\python.exe" tools\build_icon.py
if errorlevel 1 exit /b 1
echo.
echo Running core tests...
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
echo.
echo Preparing ALL voice models to embed inside the EXE...
echo Source folder: %USERPROFILE%\Desktop\TextToVoice\voices
if defined TTV_VOICE_SOURCE (
  ".venv\Scripts\python.exe" tools\bundle_models.py --source "%TTV_VOICE_SOURCE%"
) else (
  ".venv\Scripts\python.exe" tools\bundle_models.py
)
if errorlevel 1 (
  echo ERROR: Some voice models could not be embedded. Build stopped.
  exit /b 1
)
echo.
echo Running end-to-end CPU audio checks (Kokoro, Piper, WAV and MP3)...
".venv\Scripts\python.exe" tools\smoke_audio.py
if errorlevel 1 (
  echo ERROR: Voice synthesis verification failed. Build stopped.
  exit /b 1
)
echo.
echo Preparing full offline Chatterbox Nano and OpenVoice checkpoints...
".venv\Scripts\python.exe" tools\prepare_full_offline.py
if errorlevel 1 (
  echo ERROR: One or more optional engine models are missing. No EXE will be built.
  exit /b 1
)
echo.
echo Importing compatible Kokoro .pt styles from the existing voice folder...
if defined TTV_VOICE_SOURCE (
  ".venv\Scripts\python.exe" tools\bundle_pt_styles.py --source "%TTV_VOICE_SOURCE%"
) else (
  ".venv\Scripts\python.exe" tools\bundle_pt_styles.py
)
if errorlevel 1 (
  echo ERROR: Embedded PT-style preparation failed.
  exit /b 1
)
echo.
echo Testing actual CPU-only Chatterbox Nano and OpenVoice synthesis without network...
".venv\Scripts\python.exe" tools\smoke_full_offline.py
if errorlevel 1 (
  echo ERROR: Optional engine offline verification failed. No EXE will be built.
  exit /b 1
)
echo.
echo Building self-contained EXE with all included voice models...
echo First launch may take longer as bundled models are extracted...

set "ICON_ARGS="
if exist "assets\app.ico" set "ICON_ARGS=--icon=assets\app.ico"
set "PYTHONPATH=%CD%\bundle\full\openvoice_code;%PYTHONPATH%"
rem Prevent unrelated apps' ICU and runtime DLLs on PATH from entering the EXE.
set "PATH=%CD%\.venv\Scripts;%SystemRoot%\System32;%SystemRoot%"
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed ^
 --name "BGGremlin-TTV" ^
 --add-data "assets;assets" ^
 --add-data "webstudio;webstudio" ^
 --collect-all "asyncssh" ^
 --collect-all "cryptography" ^
 --add-data "bundle\voices;voices" ^
 --add-data "src\ttv;ttv" ^
 --paths "src" ^
 --add-data "bundle\full;offline" ^
 --paths "bundle\full\openvoice_code" ^
 --collect-all "openvoice" ^
 --copy-metadata "torch" ^
 --collect-all "torchaudio" ^
 --collect-all "chatterbox" ^
 --collect-all "perth" ^
 --collect-data "transformers" ^
 --copy-metadata "transformers" ^
 --hidden-import "transformers.models.auto.tokenization_auto" ^
 --hidden-import "transformers.models.gpt2.tokenization_gpt2" ^
 --hidden-import "transformers.models.gpt2.modeling_gpt2" ^
 --hidden-import "transformers.models.gpt2.configuration_gpt2" ^
 --hidden-import "transformers.models.llama.modeling_llama" ^
 --hidden-import "transformers.models.llama.configuration_llama" ^
 --hidden-import "transformers.generation.utils" ^
 --collect-data "diffusers" ^
 --recursive-copy-metadata "diffusers" ^
 --collect-all "s3tokenizer" ^
 --collect-all "safetensors" ^
 --collect-all "librosa" ^
 --collect-all "eng_to_ipa" ^
 --collect-all "inflect" ^
 --collect-all "typeguard" ^
 --collect-all "cn2an" ^
 --collect-all "pypinyin" ^
 --collect-all "jieba" ^
 --collect-all "espeakng_loader" ^
 --collect-all "piper" ^
 --collect-all "kokoro_onnx" ^
 --collect-all "imageio_ffmpeg" ^
 --collect-all "soundfile" ^
 --collect-all "onnxruntime" ^
 --hidden-import "ttv.voice.optional_worker" ^
 --hidden-import "ttv.core.verification.offline_selftest" ^
 --hidden-import "ttv.media.avatar_studio" ^
 --hidden-import "ttv.media.neural_avatar" ^
 --hidden-import "openvoice" ^
 %ICON_ARGS% main.py
if errorlevel 1 (
  echo.
  echo ERROR: PyInstaller failed - check the log above.
  exit /b 1
)
if not exist "dist\BGGremlin-TTV.exe" exit /b 1
echo.
echo Running post-build verification INSIDE the actual Windows EXE...
echo This tests local CPU speech synthesis and MP3/WAV with internet models disabled.
".venv\Scripts\python.exe" tools\verify_offline_exe.py
if errorlevel 1 (
  echo.
  echo ERROR: EXE did not pass fully offline verification.
  echo An unverified EXE may exist in dist but MUST NOT be distributed.
  exit /b 1
)
echo.
echo BUILD COMPLETE: %CD%\dist\BGGremlin-TTV.exe
echo Python, FFmpeg and TTS runtime dependencies are bundled.
echo Kokoro, Piper, Chatterbox Nano, OpenVoice V2, and the PT voice importer are embedded OFFLINE.
echo No internet, external Python installation, or model download is needed when running the EXE.
echo.
exit /b 0

:reuse_runtime
if not exist ".venv\Scripts\python.exe" (
  echo ERROR: Runtime reuse requires the existing Python 3.11 build environment.
  exit /b 1
)
".venv\Scripts\python.exe" tools\build_portable.py %*
exit /b %ERRORLEVEL%
