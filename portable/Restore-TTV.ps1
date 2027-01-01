param(
    [string]$Destination = (Join-Path $PSScriptRoot 'TTV'),
    [string[]]$ManifestNames,
    [string[]]$PartRoots,
    [string]$ReuseFileMap
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
# Read a logical ZIP across small release parts without joining it into a >4GB file.
Add-Type -TypeDefinition @'
using System;
using System.IO;
public sealed class TtvPartsStream : Stream {
    readonly string[] paths; readonly long[] offsets; long pos; FileStream current; int currentIndex=-1;
    public TtvPartsStream(string[] files) {
        paths=files; offsets=new long[files.Length+1];
        for(int i=0;i<files.Length;i++) offsets[i+1]=offsets[i]+new FileInfo(files[i]).Length;
    }
    public override bool CanRead { get { return true; } }
    public override bool CanSeek { get { return true; } }
    public override bool CanWrite { get { return false; } }
    public override long Length { get { return offsets[offsets.Length-1]; } }
    public override long Position { get { return pos; } set { Seek(value,SeekOrigin.Begin); } }
    public override long Seek(long offset,SeekOrigin origin) {
        long next=origin==SeekOrigin.Begin?offset:origin==SeekOrigin.Current?pos+offset:Length+offset;
        if(next<0 || next>Length) throw new IOException("Invalid archive position"); return pos=next;
    }
    public override int Read(byte[] buffer,int offset,int count) {
        int total=0;
        while(count>0 && pos<Length) {
            int index=0; while(index+1<paths.Length && pos>=offsets[index+1]) index++;
            if(index!=currentIndex) { if(current!=null) current.Dispose(); current=File.OpenRead(paths[index]); currentIndex=index; }
            current.Position=pos-offsets[index];
            int take=(int)Math.Min(count,offsets[index+1]-pos); int read=current.Read(buffer,offset,take);
            if(read==0) throw new EndOfStreamException("Truncated release part");
            pos+=read; offset+=read; count-=read; total+=read;
        } return total;
    }
    protected override void Dispose(bool disposing) { if(disposing && current!=null) current.Dispose(); base.Dispose(disposing); }
    public override void Flush() {}
    public override void SetLength(long value) { throw new NotSupportedException(); }
    public override void Write(byte[] buffer,int offset,int count) { throw new NotSupportedException(); }
}
'@
$targetRoot = [IO.Path]::GetFullPath($Destination).TrimEnd('\') + '\'
[IO.Directory]::CreateDirectory($targetRoot) | Out-Null
$reuseFiles = @{}
if ($ReuseFileMap) {
    $mapping = Get-Content -LiteralPath $ReuseFileMap -Raw | ConvertFrom-Json
    foreach ($property in $mapping.PSObject.Properties) { $reuseFiles[$property.Name] = [string]$property.Value }
}
if ($ManifestNames) {
    $manifests = @($ManifestNames | ForEach-Object {
        if ([IO.Path]::GetFileName($_) -cne $_) { throw 'Invalid manifest filename' }
        Get-Item -LiteralPath (Join-Path $PSScriptRoot $_) -ErrorAction Stop
    })
} else {
    $manifests = @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter 'TTV-*.json' -File | Sort-Object Name)
}
if (!$manifests.Count) { throw 'Download all release component manifests and their matching parts beside this script first.' }
Add-Type -TypeDefinition @"
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;

public static class TtvNativeFileReplacement
{
    private const uint MOVEFILE_REPLACE_EXISTING = 0x00000001;
    private const uint MOVEFILE_WRITE_THROUGH = 0x00000008;

    [DllImport(
        "kernel32.dll",
        EntryPoint = "MoveFileExW",
        CharSet = CharSet.Unicode,
        SetLastError = true,
        ExactSpelling = true
    )]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool MoveFileEx(
        string existingFileName,
        string newFileName,
        uint flags
    );

    public static void Replace(string source, string destination)
    {
        if (!MoveFileEx(
            source,
            destination,
            MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH
        ))
        {
            throw new Win32Exception(Marshal.GetLastWin32Error());
        }
    }
}
"@

$verifiedFiles = 0
$restoredFiles = 0
$linkedFiles = 0
foreach ($file in $manifests) {
    $manifest = Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json
    if (!$manifest.parts -or !$manifest.archive_sha256) { continue }
    Write-Host "Checking $($manifest.name)..."
    $parts = @()
    foreach ($part in $manifest.parts) {
        if ([IO.Path]::GetFileName($part.name) -cne $part.name) { throw 'Invalid part filename' }
        $path = Join-Path $PSScriptRoot $part.name
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
            foreach ($root in $PartRoots) {
                $candidate = Join-Path $root $part.name
                if (Test-Path -LiteralPath $candidate -PathType Leaf) { $path = $candidate; break }
            }
        }
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing release part: $($part.name)" }
        if ((Get-Item -LiteralPath $path).Length -ne $part.bytes) { throw "Wrong part length: $($part.name)" }
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $part.sha256) { throw "Checksum failed: $($part.name)" }
        $parts += $path
    }
    $stream = [TtvPartsStream]::new([string[]]$parts)
    try {
        $hasher = [Security.Cryptography.SHA256]::Create()
        try { $digest = ([BitConverter]::ToString($hasher.ComputeHash($stream))).Replace('-','').ToLowerInvariant() } finally { $hasher.Dispose() }
        if ($digest -ne $manifest.archive_sha256) { throw "Archive checksum failed: $($manifest.name)" }
        $stream.Position = 0
        $zip = [IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read,$true)
        try {
            foreach ($entry in $zip.Entries) {
                $destinationPath = [IO.Path]::GetFullPath((Join-Path $targetRoot $entry.FullName))

                if ($entry.FullName.Contains(':')) {
                    throw 'Unsafe archive entry name'
                }

                $ancestor = $destinationPath

                while ($ancestor) {
                    if (Test-Path -LiteralPath $ancestor) {
                        $item = Get-Item -LiteralPath $ancestor -Force

                        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                            throw "Unsafe destination reparse point: $ancestor"
                        }
                    }

                    $parent = [IO.Path]::GetDirectoryName($ancestor)

                    if (!$parent -or $parent -eq $ancestor) {
                        break
                    }

                    $ancestor = $parent
                }
                if (!$destinationPath.StartsWith($targetRoot,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe archive path' }
                if ($entry.FullName.EndsWith('/')) { [IO.Directory]::CreateDirectory($destinationPath) | Out-Null; continue }
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destinationPath)) | Out-Null
                $expectedHasher = [Security.Cryptography.SHA256]::Create()
                $inputStream = $entry.Open()

                try {
                    $expectedHash = [BitConverter]::ToString(
                        $expectedHasher.ComputeHash($inputStream)
                    ).Replace('-', '').ToLowerInvariant()
                }
                finally {
                    $inputStream.Dispose()
                    $expectedHasher.Dispose()
                }

                if (Test-Path -LiteralPath $destinationPath -PathType Leaf) {
                    $existing = Get-Item -LiteralPath $destinationPath -Force

                    if ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                        throw "Unsafe destination file: $destinationPath"
                    }

                    if ($existing.Length -eq $entry.Length) {
                        $existingHash = (
                            Get-FileHash -LiteralPath $destinationPath -Algorithm SHA256
                        ).Hash.ToLowerInvariant()

                        if ($existingHash -eq $expectedHash) {
                            $verifiedFiles++
                            continue
                        }
                    }
                }

                $temporary = "$destinationPath.ttv-recovery-$([Guid]::NewGuid().ToString('N'))"

                try {
                    $reuse = $reuseFiles[$entry.FullName]
                    $linked = $false
                    if ($reuse -and (Test-Path -LiteralPath $reuse -PathType Leaf)) {
                        $source = Get-Item -LiteralPath $reuse -Force
                        $sourceAncestor = $source.FullName
                        while ($sourceAncestor) {
                            $sourceItem = Get-Item -LiteralPath $sourceAncestor -Force
                            if ($sourceItem.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unsafe reuse source reparse point' }
                            $sourceParent = [IO.Path]::GetDirectoryName($sourceAncestor)
                            if (!$sourceParent -or $sourceParent -eq $sourceAncestor) { break }
                            $sourceAncestor = $sourceParent
                        }
                        if ([IO.Path]::GetPathRoot($reuse) -eq [IO.Path]::GetPathRoot($destinationPath) -and $source.Length -eq $entry.Length) {
                            $sourceHash = (Get-FileHash -LiteralPath $reuse -Algorithm SHA256).Hash.ToLowerInvariant()
                            if ($sourceHash -eq $expectedHash) {
                                New-Item -ItemType HardLink -Path $temporary -Target $source.FullName -ErrorAction Stop | Out-Null
                                $linked = $true
                            }
                        }
                    }
                    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($destinationPath))
                    $needed = if ($linked) { 0L } else { [long]$entry.Length }
                    if ($drive.AvailableFreeSpace - $needed -lt 2GB) { throw 'Restoration must preserve 2 GiB free space' }
                    if (!$linked) {
                    $inputStream = $entry.Open()

                    try {
                        $outputStream = [IO.File]::Open(
                            $temporary,
                            [IO.FileMode]::CreateNew,
                            [IO.FileAccess]::Write,
                            [IO.FileShare]::None
                        )

                        try {
                            $inputStream.CopyTo($outputStream)
                            $outputStream.Flush($true)
                        }
                        finally {
                            $outputStream.Dispose()
                        }
                    }
                    finally {
                        $inputStream.Dispose()
                    }
                    }

                    $actualHash = (
                        Get-FileHash -LiteralPath $temporary -Algorithm SHA256
                    ).Hash.ToLowerInvariant()

                    if (
                        (Get-Item -LiteralPath $temporary).Length -ne $entry.Length -or
                        $actualHash -ne $expectedHash
                    ) {
                        throw "Extracted file integrity failure: $destinationPath"
                    }

                    if ([IO.File]::Exists($destinationPath)) {
                        [TtvNativeFileReplacement]::Replace($temporary, $destinationPath)
                    }
                    else {
                        [IO.File]::Move($temporary, $destinationPath)
                    }

                    $restoredFiles++
                    if ($linked) { $linkedFiles++ }
                }
                finally {
                    if ([IO.File]::Exists($temporary)) {
                        [IO.File]::Delete($temporary)
                    }
                }
            }
        } finally { $zip.Dispose() }
    } finally { $stream.Dispose() }
}
if (!(Test-Path -LiteralPath (Join-Path $targetRoot 'Start-TTV.cmd'))) { throw 'Application component missing. Download all release components.' }
Write-Host "Restored TTV to $targetRoot. Start-TTV.cmd launches the native desktop app; phone access stays OFF."

Write-Host "Existing files verified: $verifiedFiles"
Write-Host "Files restored or repaired: $restoredFiles"
Write-Host "Checksum-verified same-volume files reused through hard links: $linkedFiles"
