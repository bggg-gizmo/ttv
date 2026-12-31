param([string]$Destination = (Join-Path $PSScriptRoot 'TTV'))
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
$manifests = @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter 'TTV-*.json' -File)
if (!$manifests.Count) { throw 'Download all release component manifests and their matching parts beside this script first.' }
foreach ($file in $manifests) {
    $manifest = Get-Content -LiteralPath $file.FullName -Raw | ConvertFrom-Json
    if (!$manifest.parts -or !$manifest.archive_sha256) { continue }
    Write-Host "Checking $($manifest.name)..."
    $parts = @()
    foreach ($part in $manifest.parts) {
        if ([IO.Path]::GetFileName($part.name) -cne $part.name) { throw 'Invalid part filename' }
        $path = Join-Path $PSScriptRoot $part.name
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
                if (!$destinationPath.StartsWith($targetRoot,[StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe archive path' }
                if ($entry.FullName.EndsWith('/')) { [IO.Directory]::CreateDirectory($destinationPath) | Out-Null; continue }
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destinationPath)) | Out-Null
                $inputStream = $entry.Open()
                try {
                    $outputStream = [IO.File]::Create($destinationPath)
                    try { $inputStream.CopyTo($outputStream) } finally { $outputStream.Dispose() }
                } finally { $inputStream.Dispose() }
            }
        } finally { $zip.Dispose() }
    } finally { $stream.Dispose() }
}
if (!(Test-Path -LiteralPath (Join-Path $targetRoot 'Start-TTV.cmd'))) { throw 'Application component missing. Download all release components.' }
Write-Host "Restored TTV to $targetRoot. Start-TTV.cmd launches the native desktop app; phone access stays OFF."
