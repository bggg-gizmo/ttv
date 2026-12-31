@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem BG Gremlin Group TTV V6 local recovery: no Actions, no pip, no model downloads.
rem Uses the full Python environment/models already obtained by V5 and
rem packs a verified folder build inside ONE self-extracting Windows EXE.
rem The console is intentionally kept open with CMD /K until YOU close it.
if /I "%~1"=="--keep-open" goto RUN
start "BG GREMLIN TTV V6 - RECOVERY" "%ComSpec%" /D /K ""%~f0" --keep-open"
if errorlevel 1 pause
exit /b
:RUN
title BG GREMLIN GROUP TTV V6 - OFFLINE RECOVERY - CLOSE WITH X
mode con: cols=118 lines=42 >nul 2>&1
set "TTV_LAUNCHER=%~f0"
set "TTV_LAUNCHER_DIR=%~dp0"
set "TTV_PS_HELPER=%TEMP%\TTV-Recovery-V6-%RANDOM%%RANDOM%.ps1"
echo.
echo  BG GREMLIN GROUP TTV - V6 OFFLINE RECOVERY
echo  =====================================================
echo  Reusing V5 downloaded Python, CPU libraries and ALL voice models.
echo  NO GitHub Actions. NO pip reinstall. NO model redownload.
echo  Visible progress and logs. Console stays open until YOU close it.
echo.
where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo ERROR: Windows PowerShell is required for local progress display.
  goto DONE
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$raw=[IO.File]::ReadAllText($env:TTV_LAUNCHER);$marker=':__TTV_V6_POWERSHELL__';$n=$raw.LastIndexOf($marker);if($n -lt 0){exit 2};$ps=$raw.Substring($n+$marker.Length)-replace '^\r?\n','';[IO.File]::WriteAllText($env:TTV_PS_HELPER,$ps)"
if errorlevel 1 (
  echo ERROR: Unable to load embedded PowerShell controller.
  goto DONE
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$t=$null;$e=$null;[void][System.Management.Automation.Language.Parser]::ParseFile($env:TTV_PS_HELPER,[ref]$t,[ref]$e);if($e.Count){foreach($issue in $e){Write-Host $issue};exit 17};exit 0"
if errorlevel 1 (
  echo ERROR: Embedded recovery controller has invalid PowerShell syntax.
  goto DONE
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%TTV_PS_HELPER%"
set "BUILD_EXIT=%ERRORLEVEL%"
if exist "%TTV_PS_HELPER%" del /q "%TTV_PS_HELPER%" >nul 2>&1
echo.
if "%BUILD_EXIT%"=="0" (
  echo  RECOVERY COMPLETED. THE SINGLE EXE WAS LAUNCHED.
) else (
  echo  RECOVERY DID NOT COMPLETE. SEE YOUR DESKTOP BGGremlin-TTV-Build\Logs.
  echo  YOUR V5 DOWNLOADS AND INSTALLED PYTHON WERE NOT DELETED.
)
:DONE
echo.
echo  THIS CMD WINDOW IS STAYING OPEN. CLOSE IT WITH X WHEN FINISHED.
exit /b
:__TTV_V6_POWERSHELL__
# BG Gremlin TTV - V6 incremental offline recovery controller.
# This script is embedded in the companion .cmd; no external PS1 is required.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'Continue'
$scriptDir = [string]$env:TTV_LAUNCHER_DIR
if (-not $scriptDir) { throw 'The CMD did not supply TTV_LAUNCHER_DIR.' }
$scriptDir = [IO.Path]::GetFullPath($scriptDir)
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (-not $desktop -or -not (Test-Path -LiteralPath $desktop)) { $desktop = $env:USERPROFILE }
$root = Join-Path $desktop 'BGGremlin-TTV-Build'
$logs = Join-Path $root 'Logs'
$tools = Join-Path $root 'Tools'
New-Item -ItemType Directory -Force -Path @($root, $logs, $tools) | Out-Null
$log = Join-Path $logs ('recovery-v6-' + (Get-Date -Format 'yyyy-MM-dd_HH-mm-ss') + '.log')
$statusFile = Join-Path $root 'BUILD-STATUS-V6.txt'
$final = Join-Path $root 'BGGremlin-TTV-FULL-OFFLINE.exe'
$source = $null
$directoryExe = $null
$global:runNumber = 0
$global:percentage = 0

function Log([string]$s) {
    $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $s
    Write-Host $line
    Add-Content -LiteralPath $log -Value $line -Encoding UTF8
}
function Bar([int]$percent, [string]$stage) {
    $global:percentage = [Math]::Max(0,[Math]::Min(100,$percent))
    $len = 36
    $fill = [int][Math]::Floor($global:percentage * $len / 100)
    $line = '[{0}] {1,3}%  {2}' -f (('#' * $fill) + ('-' * ($len-$fill))), $global:percentage, $stage
    Write-Host ''; Write-Host $line -ForegroundColor Cyan
    Add-Content -LiteralPath $log -Value $line -Encoding UTF8
    Write-Progress -Id 1 -Activity 'TTV V6 - reuse downloaded models; recover offline EXE' -Status $stage -PercentComplete $global:percentage
}
function Save-Status([string]$state) {
    $body = @"
BG GREMLIN GROUP TTV - V6 INCREMENTAL LOCAL RECOVERY

STATUS: $state
SOURCE: $source
LOG: $log
WORKING FOLDER: $root
TESTED FOLDER EXE: $directoryExe
FINAL SINGLE EXE (only if completed): $final

V6 does NOT create a new Python environment and does NOT reinstall any package.
It reuses the already-downloaded voice models and libraries from V5.
The only permitted new download is a SMALL 7-Zip/LZMA packaging tool if needed.
No GitHub Actions, hosted runner, cloud job, or model re-download.
"@
    Set-Content -LiteralPath $statusFile -Value $body -Encoding UTF8
    try { Set-Content -LiteralPath (Join-Path $scriptDir 'TTV-RECOVERY-LOCATION.txt') -Value $body -Encoding UTF8 } catch { }
}
function Q([string]$value) {
    # Windows arguments, including trailing backslashes before closing quotes.
    if ($value -notmatch '[\s"]') { return $value }
    $escaped = $value -replace '(\\*)"', '$1$1\"'
    $escaped = $escaped -replace '(\\+)$', '$1$1'
    return '"' + $escaped + '"'
}
function Run {
    param([string]$Title,[string]$Exe,[string[]]$Arguments,[int]$From,[int]$To,[string]$Cwd)
    Bar $From $Title
    $global:runNumber++
    $id = $global:runNumber
    $out = Join-Path $logs ('v6-command-' + $id + '-stdout.txt')
    $err = Join-Path $logs ('v6-command-' + $id + '-stderr.txt')
    if (-not $Cwd) { $Cwd = $source }
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { throw "Missing executable for $Title : $Exe" }
    if (-not (Test-Path -LiteralPath $Cwd -PathType Container)) { throw "Invalid working folder: $Cwd" }
    $argsText = (@($Arguments) | ForEach-Object { Q ([string]$_) }) -join ' '
    Log "COMMAND $id : $Title"
    Log "PROGRAM: $Exe"
    Log "WORKDIR: $Cwd"
    Log "ARGS: $argsText"
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Exe
    $psi.Arguments = $argsText
    $psi.WorkingDirectory = $Cwd
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $psi
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $outWrite = $null; $errWrite = $null; $outRead = $null; $errRead = $null
    $prevOut = 0L; $prevErr = 0L; $lastHeartbeat = 0L
    try {
        $outWrite = [IO.File]::Open($out,[IO.FileMode]::Create,[IO.FileAccess]::Write,[IO.FileShare]::ReadWrite)
        $errWrite = [IO.File]::Open($err,[IO.FileMode]::Create,[IO.FileAccess]::Write,[IO.FileShare]::ReadWrite)
        if (-not $process.Start()) { throw "Cannot start $Exe" }
        $ot = $process.StandardOutput.BaseStream.CopyToAsync($outWrite)
        $et = $process.StandardError.BaseStream.CopyToAsync($errWrite)
        do {
            Start-Sleep -Milliseconds 700
            $process.Refresh()
            $seconds = [long]$sw.Elapsed.TotalSeconds
            # Show new output in bounded batches, keep complete raw output files.
            foreach ($channel in @('stdout','stderr')) {
                $file = if ($channel -eq 'stdout') { $out } else { $err }
                try {
                    if (-not (Test-Path -LiteralPath $file)) { continue }
                    $read = [IO.File]::Open($file,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
                    try {
                        $previous = if ($channel -eq 'stdout') {$prevOut} else {$prevErr}
                        if ($read.Length -gt $previous) {
                            $null = $read.Seek($previous,[IO.SeekOrigin]::Begin)
                            $buffer = New-Object byte[] ([int][Math]::Min(131072, $read.Length-$previous))
                            $n = $read.Read($buffer,0,$buffer.Length)
                            $chunk = [Text.Encoding]::UTF8.GetString($buffer,0,$n)
                            $lines = $chunk -split "`n"
                            # Keep the GUI usable even when PyInstaller prints thousands of lines.
                            if ($lines.Count -gt 80) { $lines = $lines[($lines.Count-80)..($lines.Count-1)] }
                            foreach ($line in $lines) {
                                $line = $line.TrimEnd("`r")
                                if ($line.Length -gt 0) { Write-Host ("[{0}] {1}" -f $channel, $line) }
                            }
                            if ($channel -eq 'stdout') {$prevOut += $n} else {$prevErr += $n}
                        }
                    } finally { $read.Dispose() }
                } catch { }
            }
            if ($seconds -ge $lastHeartbeat + 20 -and -not $process.HasExited) {
                Log ("STILL WORKING: $Title - $seconds seconds elapsed; models are NOT being re-downloaded")
                Write-Progress -Id 1 -Activity 'TTV V6 incremental recovery' -Status "$Title ($seconds seconds)" -PercentComplete $global:percentage
                $lastHeartbeat = $seconds
            }
            if ($sw.Elapsed.TotalHours -gt 3) { try {$process.Kill()}catch{}; throw "Timed out after 3 hours: $Title" }
        } while (-not $process.HasExited)
        $process.WaitForExit()
        [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]]@($ot,$et))
        $outWrite.Flush(); $errWrite.Flush()
        $code = [int]$process.ExitCode
        Log "NUMERIC EXIT CODE: $code : $Title"
    } finally {
        $sw.Stop()
        if($outWrite){$outWrite.Dispose()}; if($errWrite){$errWrite.Dispose()}; $process.Dispose()
    }
    if ($code -ne 0) {
        Log "FAILED $Title; details in $err and $out"
        foreach($line in (Get-Content -LiteralPath $err -Tail 18 -ErrorAction SilentlyContinue)){Log "ERROR: $line"}
        foreach($line in (Get-Content -LiteralPath $out -Tail 8 -ErrorAction SilentlyContinue)){Log "OUTPUT: $line"}
        throw "FAILED at $Title (exit code $code). See the saved logs above."
    }
    Bar $To "$Title - completed"
}
function Find-Source {
    $locations = @((Split-Path -Parent $scriptDir),$scriptDir, (Join-Path $env:USERPROFILE 'Downloads'),$desktop)
    foreach($parent in $locations){
        foreach($sub in @('','ttv-src','ttv-main','ttv','TextToVoice\ttv-src','TextToVoice\ttv-main')){
            $candidate = if ($sub){Join-Path $parent $sub}else{$parent}
            if ((Test-Path -LiteralPath (Join-Path $candidate 'main.py') -PathType Leaf) -and
                ((Test-Path -LiteralPath (Join-Path $candidate 'src\ttv\voice\optional_worker.py') -PathType Leaf) -or (Test-Path -LiteralPath (Join-Path $candidate 'optional_worker.py') -PathType Leaf)) -and
                ((Test-Path -LiteralPath (Join-Path $candidate 'tools\prepare_full_offline.py') -PathType Leaf) -or (Test-Path -LiteralPath (Join-Path $candidate 'prepare_full_offline.py') -PathType Leaf))) {
                return [IO.Path]::GetFullPath($candidate)
            }
        }
    }
    throw 'Could not locate ttv-src/main.py. V6 needs the fully prepared source folder from the V5 build.'
}
function Check-Staged {
    $packagedSource = Test-Path -LiteralPath (Join-Path $source 'src\ttv')
    $code = if ($packagedSource) {@('main.py','src\ttv\voice\optional_worker.py','src\ttv\core\optional_engines.py','src\ttv\core\verification\offline_selftest.py')} else {@('main.py','optional_worker.py','optional_engines.py','offline_selftest.py')}
    $needed = $code + @(
        'bundle\voices','bundle\full\nano','bundle\full\openvoice_models\converter\checkpoint.pth',
        'bundle\full\openvoice_code\openvoice\api.py',
        'bundle\full\kokoro_styles\manifest.json',
        '.venv\Scripts\python.exe'
    )
    foreach ($part in $needed) {
        $path = Join-Path $source $part
        if (-not (Test-Path -LiteralPath $path)) { throw "Missing prior V5 build asset: $path. No downloads will be attempted." }
    }
    $nanoWeights = Join-Path $source 'bundle\full\nano\t3_nano_v1.safetensors'
    if ((Get-Item -LiteralPath $nanoWeights).Length -lt 100MB) { throw 'Chatterbox Nano weights are incomplete in existing cache.' }
    $ckpt = Join-Path $source 'bundle\full\openvoice_models\converter\checkpoint.pth'
    if ((Get-Item -LiteralPath $ckpt).Length -lt 50MB) { throw 'OpenVoice V2 checkpoint appears incomplete.' }
    $venv = Join-Path $source '.venv\Scripts\python.exe'
    Run -Title 'Check existing Python + Torch CPU (no pip)' -Exe $venv -Arguments @('-c','import sys,torch;assert sys.version_info[:2]==(3,11);assert not torch.cuda.is_available();print("Existing CPU Python and Torch verified")') -From 4 -To 7 -Cwd $source
    Log 'All downloaded V5 libraries/models are present; reusing existing files.'
    return $venv
}
function Get-SmallTool([string]$url,[string]$target,[string]$sha256) {
    if (Test-Path -LiteralPath $target -PathType Leaf) {
        $oldHash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($oldHash -eq $sha256) {
            Log "Reusing SHA256-verified existing SFX packaging tool: $target"
            return
        }
        Log "Existing SFX tool has unexpected hash; will replace ONLY this small utility: $target"
        Remove-Item -LiteralPath $target -Force
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Log "Retrieving small OFFICIAL 7-Zip packaging utility (NOT voices or Python): $url"
    Invoke-WebRequest -Uri $url -OutFile $target -UseBasicParsing -TimeoutSec 300
    if ((Get-Item -LiteralPath $target).Length -lt 10000) { Remove-Item $target -Force; throw "Packaging-tool download is incomplete: $url" }
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $sha256) {
        Remove-Item -LiteralPath $target -Force
        throw "7-Zip supply-chain verification failed (unexpected SHA256): $url"
    }
    Log "Verified official packaging utility SHA256: $actual"
}
function Ensure-SfxTools {
    $sdkRoot = Join-Path $tools 'LZMA-SDK-26.03'
    New-Item -ItemType Directory -Path $sdkRoot -Force | Out-Null
    $cmd7z = $null
    foreach ($path in @('C:\Program Files\7-Zip\7z.exe','C:\Program Files (x86)\7-Zip\7z.exe')){
        if (Test-Path -LiteralPath $path -PathType Leaf){$cmd7z=$path;break}
    }
    if (-not $cmd7z){
        $cmd7z = Join-Path $sdkRoot '7zr.exe'
        $sevenHash = 'ad4c82fadcbdf93c03b4fc440f300509c7d60c5c2f4d183e35d9d70d6957037d'
        try { Get-SmallTool 'https://github.com/ip7z/7zip/releases/download/26.03/7zr.exe' $cmd7z $sevenHash }
        catch { Get-SmallTool 'https://www.7-zip.org/a/7zr.exe' $cmd7z $sevenHash }
    }
    $sfx = Get-ChildItem -LiteralPath $sdkRoot -Recurse -File -Filter '7zSD.sfx' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $sfx) {
        $archive = Join-Path $sdkRoot 'lzma2603.7z'
        $sdkHash = '86c213f752520ab5325c310f50bef63ec344b56dd1c80b0246d06dc6cec953b2'
        try { Get-SmallTool 'https://github.com/ip7z/7zip/releases/download/26.03/lzma2603.7z' $archive $sdkHash }
        catch { Get-SmallTool 'https://www.7-zip.org/a/lzma2603.7z' $archive $sdkHash }
        Run -Title 'Unpack small official LZMA SDK (self-extractor module)' -Exe $cmd7z -Arguments @('x','-y',('-o' + (Join-Path $sdkRoot 'sdk')),$archive) -From 74 -To 77 -Cwd $sdkRoot
        $sfx = Get-ChildItem -LiteralPath $sdkRoot -Recurse -File -Filter '7zSD.sfx' | Select-Object -First 1
        if (-not $sfx){$sfx=Get-ChildItem -LiteralPath $sdkRoot -Recurse -File -Filter '7zS2.sfx' | Select-Object -First 1}
    }
    if (-not $sfx -or $sfx.Length -lt 10000) {throw 'Official LZMA SDK did not contain a usable installer SFX module.'}
    Log "Using archive tool: $cmd7z"
    Log "Using official self-extractor module: $($sfx.FullName)"
    return @($cmd7z,$sfx.FullName)
}
function Wrap-Sfx([string]$sfxModule,[string]$archive,[string]$destination) {
    $config = Join-Path $root 'TTV-SFX-CONFIG.txt'
    $configBody = @'
;!@Install@!UTF-8!
Title="BG Gremlin Group TTV - Fully Offline CPU Voice Studio"
Progress="yes"
RunProgram="BGGremlin-TTV.exe"
;!@InstallEnd@!
'@
    # No BOM; special 7-Zip SFX header must start at byte zero of the config.
    [IO.File]::WriteAllText($config, $configBody.TrimStart() + "`n", [Text.UTF8Encoding]::new($false))
    $tempFile = $destination + '.new'
    if (Test-Path -LiteralPath $tempFile) { Remove-Item -LiteralPath $tempFile -Force }
    $dest = [IO.File]::Open($tempFile,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {
        foreach ($piece in @($sfxModule,$config,$archive)) {
            $read = [IO.File]::OpenRead($piece)
            try { $read.CopyTo($dest,1048576) } finally {$read.Dispose()}
        }
        $dest.Flush()
    } finally { $dest.Dispose() }
    $expected = (Get-Item $sfxModule).Length + (Get-Item $config).Length + (Get-Item $archive).Length
    $got = (Get-Item $tempFile).Length
    if ($got -ne $expected) { throw "Incomplete SFX EXE write: $got bytes, expected $expected" }
    $head = [IO.File]::OpenRead($tempFile)
    try {
        if ($head.ReadByte() -ne 77 -or $head.ReadByte() -ne 90) {throw 'Output is not a valid Windows MZ executable.'}
    } finally {$head.Dispose()}
    # Verify archive overlay matches the verified .7z payload byte-for-byte.
    $offset = (Get-Item $sfxModule).Length + (Get-Item $config).Length
    $read = [IO.File]::OpenRead($tempFile)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $null = $read.Seek($offset,[IO.SeekOrigin]::Begin)
        $overlayHash = [BitConverter]::ToString($sha.ComputeHash($read)).Replace('-','').ToLowerInvariant()
    } finally {$sha.Dispose();$read.Dispose()}
    $archiveHash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($overlayHash -ne $archiveHash) {throw 'Self-extractor overlay SHA256 mismatch: package bytes were corrupted.'}
    Move-Item -LiteralPath $tempFile -Destination $destination -Force
    Log 'SFX payload and installer stub concatenation verified byte-for-byte.'
}

try {
    Bar 0 'Recovering cached full-offline TTV without reinstalling anything'
    $source = Find-Source
    Log "REUSING SOURCE: $source"
    Save-Status 'IN PROGRESS'
    $py = Check-Staged
    Bar 8 'Existing Python, CPU Torch and models verified - no new downloads'
    Log "REUSING PRIVATE VENV: $py"
    Log 'V5 already passed offline engine tests; V6 verifies the packaged onedir app again.'
    $distRoot = Join-Path $source 'dist-recovery-v6'
    $folder = Join-Path $distRoot 'BGGremlin-TTV'
    $directoryExe = Join-Path $folder 'BGGremlin-TTV.exe'
    $workRoot = Join-Path $source 'build-recovery-v6'
    $pyargs = @('-m','PyInstaller','--noconfirm','--onedir','--windowed',
                '--name','BGGremlin-TTV','--distpath',$distRoot,'--workpath',$workRoot,
                '--add-data','assets;assets',
                '--add-data','bundle\voices;voices',
                '--add-data','bundle\full;offline',
                '--add-data','optional_worker.py;.',
                '--hidden-import','optional_worker',
                '--hidden-import','offline_selftest','--hidden-import','openvoice')
    if (Test-Path -LiteralPath (Join-Path $source 'src\ttv')) {
        $pyargs = $pyargs | ForEach-Object { switch ($_){ 'optional_worker.py;.' {'src\ttv;ttv'}; 'optional_worker' {'ttv.voice.optional_worker'}; 'offline_selftest' {'ttv.core.verification.offline_selftest'}; default {$_} } }
        $pyargs += @('--paths','src')
    }
    $packages = @('torch','torchaudio','chatterbox','perth','transformers','diffusers',
                  's3tokenizer','safetensors','librosa','eng_to_ipa','cn2an','pypinyin',
                  'jieba','espeakng_loader','piper','kokoro_onnx','imageio_ffmpeg',
                  'soundfile','onnxruntime')
    foreach($pkg in $packages){$pyargs += @('--collect-all',$pkg)}
    if (Test-Path -LiteralPath (Join-Path $source 'assets\app.ico')) {$pyargs+=@('--icon','assets\app.ico')}
    $pyargs += 'main.py'
    Run -Title 'Build Windows app FOLDER from existing local models/libraries' -Exe $py -Arguments $pyargs -From 8 -To 65 -Cwd $source
    if (-not (Test-Path -LiteralPath $directoryExe -PathType Leaf)) {throw "No working folder EXE at $directoryExe"}
    if ((Get-Item -LiteralPath $directoryExe).Length -lt 10000) {throw 'The folder EXE is unexpectedly small.'}
    $internal = Join-Path $folder '_internal'
    if (-not (Test-Path -LiteralPath $internal -PathType Container)) {throw 'Missing _internal bundle directory; cannot run offline.'}
    $result = Join-Path $root 'v6-offline-test-result.json'
    if (Test-Path -LiteralPath $result) { Remove-Item -LiteralPath $result -Force }
    $env:HF_HUB_OFFLINE='1'
    $env:TRANSFORMERS_OFFLINE='1'
    $env:HF_HUB_DISABLE_TELEMETRY='1'
    $env:CUDA_VISIBLE_DEVICES='-1'
    Run -Title 'Test the ACTUAL folder EXE: all engines, CPU-only, offline' -Exe $directoryExe -Arguments @('--ttv-self-test',$result) -From 65 -To 73 -Cwd $folder
    if (-not (Test-Path -LiteralPath $result -PathType Leaf)) {throw 'Folder EXE produced no offline synthesis test report.'}
    $report = Get-Content -LiteralPath $result -Raw | ConvertFrom-Json
    if ($report.result -ne 'passed') {throw "Folder EXE offline test failed. Report: $result"}
    Log ('PASSED packaged offline verification: ' + (ConvertTo-Json $report -Compress -Depth 5))
    Bar 74 'Packaged folder fully verified; wrapping into one EXE'
    $sdk = Ensure-SfxTools
    $archiver = [string]$sdk[0]
    $module = [string]$sdk[1]
    $archive = Join-Path $root 'BGGremlin-TTV-v6-payload.7z'
    if (Test-Path -LiteralPath $archive) {Remove-Item -LiteralPath $archive -Force}
    Run -Title 'Compress verified folder as one self-extracting payload (limited RAM)' -Exe $archiver -Arguments @('a','-t7z','-mx=3','-md=32m','-mmt=2','-y',$archive,'*') -From 77 -To 90 -Cwd $folder
    Run -Title 'Test packed archive integrity before wrapping' -Exe $archiver -Arguments @('t',$archive) -From 90 -To 94 -Cwd $root
    Bar 94 'Attach verified data archive to official Windows SFX launcher'
    Wrap-Sfx -sfxModule $module -archive $archive -destination $final
    Bar 98 'Single EXE created; prepare output and launch'
    $sizeGiB = [Math]::Round((Get-Item -LiteralPath $final).Length / 1GB,2)
    Log "COMPLETE: $final"
    Log "SINGLE EXE FILE SIZE: $sizeGiB GiB"
    Log "VERIFIED BACKUP FOLDER EXE: $directoryExe"
    Log 'First launch self-extracts models to a temporary directory and displays extraction progress.'
    Save-Status 'SUCCESS: onedir EXE passed offline voice tests, archive integrity passed and SFX overlay verified'
    Bar 100 'COMPLETE - Open finished self-extracting offline EXE'
    Write-Progress -Id 1 -Activity 'TTV V6 recovery' -Completed
    Start-Process -FilePath explorer.exe -ArgumentList @($root) | Out-Null
    Start-Process -FilePath $final -WorkingDirectory $root -ErrorAction Stop | Out-Null
    Log 'EXE launch was requested. The CMD window stays open until YOU close it.'
    exit 0
} catch {
    Write-Progress -Id 1 -Activity 'TTV V6 recovery' -Completed
    Log '============================================================'
    Log 'RECOVERY STOPPED - no unchecked package will be labelled successful'
    Log ('REASON: ' + $_.Exception.Message)
    Log ('ERROR AT: ' + $_.InvocationInfo.PositionMessage)
    if ($_.ScriptStackTrace){Log ('STACK TRACE: ' + $_.ScriptStackTrace)}
    Log "REUSABLE SOURCE + ORIGINAL V5 DOWNLOADS: $source"
    Log "LOG: $log"
    Log 'The already-built V5 EXE and all downloaded checkpoints have not been deleted.'
    Save-Status ('FAILED: ' + $_.Exception.Message)
    try{Start-Process -FilePath explorer.exe -ArgumentList @($root)|Out-Null}catch{}
    exit 1
}
