param([switch]$RemoveUserData)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')
if ([IO.Path]::GetPathRoot($root).TrimEnd('\') -eq $root) { throw 'Refusing to uninstall from a drive root.' }
$marker=Join-Path $root '.ttv-install.json'
if (!(Test-Path -LiteralPath $marker -PathType Leaf)) { throw 'This folder was not installed by Install-TTV.ps1.' }
$record=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
if ($record.application -ne 'BGGremlin-TTV') { throw 'Invalid TTV installation marker.' }
if (Get-Process -Name 'BGGremlin-TTV' -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq (Join-Path $root 'app\BGGremlin-TTV.exe')}) { throw 'Close TTV before uninstalling.' }
foreach($name in @('app','android','installers','Start-TTV.cmd','Setup-Phone.cmd','READ-ME.txt')) {
    $item=Join-Path $root $name
    if (Test-Path -LiteralPath $item) { Remove-Item -LiteralPath $item -Recurse -Force }
}
if ($RemoveUserData) {
    foreach($name in @('data','OUTPUTS')) { $item=Join-Path $root $name; if (Test-Path -LiteralPath $item) { Remove-Item -LiteralPath $item -Recurse -Force } }
}
$shortcut=Join-Path ([Environment]::GetFolderPath('Desktop')) 'TTV.lnk'
if (Test-Path -LiteralPath $shortcut) {
    $shell=New-Object -ComObject WScript.Shell
    if ($shell.CreateShortcut($shortcut).TargetPath -eq (Join-Path $root 'Start-TTV.cmd')) { Remove-Item -LiteralPath $shortcut -Force }
}
Remove-Item -LiteralPath $marker -Force
Write-Host "TTV application removed from $root. Personal files were preserved unless -RemoveUserData was supplied."
