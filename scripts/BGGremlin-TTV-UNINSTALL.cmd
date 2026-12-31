@echo off
setlocal EnableExtensions
title BG Gremlin TTV - Uninstall
cd /d "%~dp0.."

echo.
echo  BG GREMLIN GROUP  /  TTV  /  UNINSTALL
echo  ==================================================
echo.
echo  This removes the program's own downloaded storage:
echo.
echo    %LOCALAPPDATA%\BGGremlinGroup\TTV\engines    (speech, avatar, image engines)
echo    %LOCALAPPDATA%\BGGremlinGroup\TTV\cache      (narration cache)
echo    %LOCALAPPDATA%\BGGremlinGroup\TTV\actors     (imported voice references)
echo    %LOCALAPPDATA%\BGGremlinGroup\TTV\voicecards (voice model cards)
echo    %LOCALAPPDATA%\BGGremlinGroup\TTV\training   (prepared datasets)
echo    %APPDATA%\BGGremlinGroup\TTV\settings.json   (settings)
echo.
echo  NEVER touched: this folder, the program itself, IMAGE_OUT,
echo  VOICE_OUT, VIDEO_OUT, MISC and your own voices folder.
echo.
echo  Type exactly  UNINSTALL  to continue, or press Enter to cancel.
set "ANSWER="
set /p "ANSWER=  > "
if /i not "%ANSWER%"=="UNINSTALL" goto cancelled

echo.
echo  Removing storage...
if exist "%LOCALAPPDATA%\BGGremlinGroup\TTV" rmdir /s /q "%LOCALAPPDATA%\BGGremlinGroup\TTV"
if exist "%APPDATA%\BGGremlinGroup\TTV\settings.json" del /q "%APPDATA%\BGGremlinGroup\TTV\settings.json"
if exist "%APPDATA%\BGGremlinGroup\TTV" rmdir /s /q "%APPDATA%\BGGremlinGroup\TTV" 2>nul

echo.
echo  Done. The program and your recordings are still here; delete this folder
echo  yourself when you want the program gone too.
echo.
pause
exit /b 0

:cancelled
echo.
echo  Cancelled. Nothing was removed.
echo.
pause
exit /b 1
