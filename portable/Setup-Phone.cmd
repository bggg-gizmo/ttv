@echo off
setlocal
if not exist "%ProgramFiles%\Tailscale\tailscale.exe" (
  if exist "%~dp0installers\tailscale-amd64.msi" (
    start /wait "" msiexec.exe /i "%~dp0installers\tailscale-amd64.msi"
  ) else (
    start "" "https://tailscale.com/download/windows"
  )
)
echo Sign into Tailscale on this PC and install Tailscale on your phone.
echo Pair both with your own account. Then open TTV's Web / Phone Studio
echo and select Enable private phone link through Tailscale.
echo Keep TTV running on this PC and the USB connected.
pause
