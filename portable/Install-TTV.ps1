param([string]$Destination=(Join-Path $env:LOCALAPPDATA 'BGGremlinGroup\TTV-Desktop'),[switch]$NoShortcut)
$ErrorActionPreference='Stop'
$source=[IO.Path]::GetFullPath($PSScriptRoot)
$target=[IO.Path]::GetFullPath($Destination)
if (!(Test-Path -LiteralPath (Join-Path $source 'app\BGGremlin-TTV.exe'))) { throw 'Run this installer from the complete TTV folder.' }
if ($target.StartsWith($source.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase) -or $source.StartsWith($target.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Choose a separate installation folder.' }
if (Test-Path -LiteralPath $target) {
    $marker=Join-Path $target '.ttv-install.json'
    if (!(Test-Path -LiteralPath $marker)) { throw 'Destination exists and is not a TTV installation.' }
    $existing=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
    if ($existing.application -ne 'BGGremlin-TTV') { throw 'Destination is not a TTV installation.' }
}
[IO.Directory]::CreateDirectory($target) | Out-Null
$toCopy=@('app','android','installers','Start-TTV.cmd','Setup-Phone.cmd','READ-ME.txt','Uninstall-TTV.ps1')
foreach($name in $toCopy) {
    $item=Join-Path $source $name
    if (!(Test-Path -LiteralPath $item)) { continue }
    $destinationItem=Join-Path $target $name
    if (Test-Path -LiteralPath $item -PathType Container) {
        & robocopy.exe $item $destinationItem /E /R:1 /W:1 /NFL /NDL /NJH /NJS | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "Could not copy $name to the installation folder." }
    } else { Copy-Item -LiteralPath $item -Destination $destinationItem -Force }
}
@{application='BGGremlin-TTV';format=1;installed=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $target '.ttv-install.json') -Encoding utf8
if (!$NoShortcut) {
    $shell=New-Object -ComObject WScript.Shell
    $shortcut=$shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'TTV.lnk'))
    $shortcut.TargetPath=Join-Path $target 'Start-TTV.cmd';$shortcut.WorkingDirectory=$target;$shortcut.Save()
}
Write-Host "TTV installed at $target. Run Start-TTV.cmd. User data and OUTPUTS stay in this folder."
