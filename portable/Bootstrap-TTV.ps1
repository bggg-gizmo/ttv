param(
    [Parameter(Mandatory=$true)]
    [string]$Destination,

    [string]$Cache = (Join-Path $env:LOCALAPPDATA 'BGGremlinGroup\TTV-DownloadCache'),

    [switch]$DownloadOnly
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$repo = 'bggg-gizmo/ttv'
$branch = 'main'

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Destination = [IO.Path]::GetFullPath($Destination)
$Cache = [IO.Path]::GetFullPath($Cache)

if (
    $Destination -eq $Cache -or
    $Destination.StartsWith($Cache.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or
    $Cache.StartsWith($Destination.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)
) {
    throw 'The download cache and installation destination must be separate.'
}

if (!$DownloadOnly -and (Test-Path -LiteralPath $Destination)) {
    throw 'Choose a new installation destination. Existing installations will not be overwritten.'
}

if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) {
    throw 'Git for Windows is required for authenticated repository access.'
}

$token = $env:GITHUB_TOKEN

if (!$token) {
    $credentialInput = "protocol=https`nhost=github.com`n`n"
    $credentialOutput = $credentialInput | & git.exe credential fill

    if ($LASTEXITCODE -ne 0) {
        throw 'GitHub authentication failed.'
    }

    foreach ($line in $credentialOutput) {
        if ($line.StartsWith('password=')) {
            $token = $line.Substring(9)
        }
    }

    Remove-Variable credentialOutput -ErrorAction SilentlyContinue
}

if (!$token) {
    throw 'No GitHub credentials available.'
}

$headers = @{
    Authorization = "Bearer $token"
    Accept = 'application/vnd.github+json'
    'User-Agent' = 'TTV-Bootstrap'
    'X-GitHub-Api-Version' = '2022-11-28'
}

New-Item -ItemType Directory -Path $Cache -Force | Out-Null

$commit = Invoke-RestMethod `
    -Uri "https://api.github.com/repos/$repo/commits/$branch" `
    -Headers $headers

$revision = $commit.sha

Write-Host "Distribution source: $revision"

function Get-MainFile {
    param(
        [string]$RepositoryPath,
        [string]$OutputPath
    )

    $rawHeaders = $headers.Clone()
    $rawHeaders.Accept = 'application/vnd.github.raw+json'

    $uri = "https://api.github.com/repos/$repo/contents/${RepositoryPath}?ref=$revision"

    Invoke-WebRequest `
        -Uri $uri `
        -Headers $rawHeaders `
        -OutFile $OutputPath `
        -UseBasicParsing `
        -TimeoutSec 1800
}

function Test-FileIntegrity {
    param(
        [string]$Path,
        [long]$Bytes,
        [string]$SHA256
    )

    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) {
        return $false
    }

    if ((Get-Item -LiteralPath $Path).Length -ne $Bytes) {
        return $false
    }

    return (
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() `
        -eq $SHA256.ToLowerInvariant()
    )
}

$indexPath = Join-Path $Cache 'distribution.json'

Get-MainFile `
    -RepositoryPath 'portable/distribution/distribution.json' `
    -OutputPath $indexPath

$index = Get-Content -LiteralPath $indexPath -Raw | ConvertFrom-Json

if (
    $index.format -ne 1 -or
    $index.application -ne 'BGGremlin-TTV' -or
    $index.repository -ne $repo -or
    $index.branch -ne $branch
) {
    throw 'Invalid distribution index.'
}

$release = Invoke-RestMethod `
    -Uri "https://api.github.com/repos/$repo/releases/$($index.release_id)" `
    -Headers $headers

if ($release.draft) {
    throw 'Distribution release is still a draft.'
}

$assets = @{}

foreach ($asset in $release.assets) {
    $assets[$asset.name] = $asset
}

$work = Join-Path $Cache $revision

New-Item -ItemType Directory -Path $work -Force | Out-Null

foreach ($component in $index.components) {
    $manifestName = [IO.Path]::GetFileName($component)
    $manifestPath = Join-Path $work $manifestName

    Get-MainFile `
        -RepositoryPath $component `
        -OutputPath $manifestPath

    $manifest = Get-Content -LiteralPath $manifestPath -Raw |
        ConvertFrom-Json

    foreach ($part in $manifest.parts) {
        if ([IO.Path]::GetFileName($part.name) -cne $part.name) {
            throw 'Invalid archive part filename.'
        }

        $path = Join-Path $work $part.name

        if (Test-FileIntegrity $path $part.bytes $part.sha256) {
            Write-Host "PASS: Cached $($part.name)"
            continue
        }

        $candidates = @(
            (Join-Path $Cache $part.name)
        )

        $candidates += @(
            Get-ChildItem -LiteralPath $Cache -Directory |
                Where-Object {
                    $_.FullName -ne $work -and
                    $_.Name -match '^[0-9a-f]{40}$'
                } |
                ForEach-Object {
                    Join-Path $_.FullName $part.name
                }
        )

        $reused = $false

        foreach ($candidate in $candidates) {
            if (Test-FileIntegrity $candidate $part.bytes $part.sha256) {
                Move-Item -LiteralPath $candidate -Destination $path -Force
                Write-Host "PASS: Reused existing archive $($part.name)"
                $reused = $true
                break
            }
        }

        if ($reused) {
            continue
        }

        $asset = $assets[$part.name]

        if (!$asset) {
            throw "Release asset missing: $($part.name)"
        }

        if (
            $asset.state -ne 'uploaded' -or
            $asset.size -ne $part.bytes -or
            $asset.digest -ne "sha256:$($part.sha256)"
        ) {
            throw "Remote asset integrity mismatch: $($part.name)"
        }

        $downloadHeaders = $headers.Clone()
        $downloadHeaders.Accept = 'application/octet-stream'

        $temporary = "$path.partial"
        $completed = $false

        for ($attempt = 1; $attempt -le 5; $attempt++) {
            try {
                Write-Host "Downloading $($part.name), attempt $attempt"

                Invoke-WebRequest `
                    -Uri "https://api.github.com/repos/$repo/releases/assets/$($asset.id)" `
                    -Headers $downloadHeaders `
                    -OutFile $temporary `
                    -UseBasicParsing `
                    -TimeoutSec 7200

                if (!(Test-FileIntegrity $temporary $part.bytes $part.sha256)) {
                    throw "Downloaded archive part failed integrity verification."
                }

                Move-Item -LiteralPath $temporary -Destination $path -Force

                $completed = $true
                Write-Host "PASS: $($part.name)"
                break
            }
            catch {
                Write-Warning $_.Exception.Message

                if ($attempt -eq 5) {
                    throw
                }

                Start-Sleep -Seconds (15 * $attempt)
            }
        }

        if (!$completed) {
            throw "Download incomplete: $($part.name)"
        }
    }
}

$exe = Join-Path $work 'BGGremlin-TTV.exe'

if (!(Test-FileIntegrity $exe $index.executable_bytes $index.executable_sha256)) {
    $verifiedDownload = $false

    for ($attempt = 1; $attempt -le 5; $attempt++) {
        try {
            Get-MainFile `
                -RepositoryPath $index.executable_path `
                -OutputPath "$exe.partial"

            if (Test-FileIntegrity "$exe.partial" $index.executable_bytes $index.executable_sha256) {
                $verifiedDownload = $true
                break
            }

            Write-Warning "Executable download failed integrity verification on attempt $attempt."
        }
        catch {
            Write-Warning "Executable download attempt $attempt failed: $($_.Exception.Message)"
        }

        if ($attempt -lt 5) {
            Start-Sleep -Seconds (10 * $attempt)
        }
    }

    if (!$verifiedDownload) {
        throw 'Executable integrity verification failed after five attempts.'
    }

    Move-Item -LiteralPath "$exe.partial" -Destination $exe -Force
}

$restore = Join-Path $work 'Restore-TTV.ps1'

Get-MainFile `
    -RepositoryPath $index.restore_script `
    -OutputPath $restore

Get-MainFile `
    -RepositoryPath $index.build_manifest `
    -OutputPath (Join-Path $work 'build-manifest.json')

Get-MainFile `
    -RepositoryPath $index.verification_report `
    -OutputPath (Join-Path $work 'verification-report.json')

$report = Get-Content `
    -LiteralPath (Join-Path $work 'verification-report.json') `
    -Raw | ConvertFrom-Json

if (!$report.ok -or !$report.frozen) {
    throw 'Packaged verification evidence is invalid.'
}

if ($DownloadOnly) {
    Write-Host "PASS: Distribution downloaded and verified at $work"
    return
}

$staging = "$Destination.installing"

if (Test-Path -LiteralPath $staging) {
    $stagingItem = Get-Item -LiteralPath $staging -Force

    if (!$stagingItem.PSIsContainer) {
        throw "Invalid installation staging path: $staging"
    }

    if ($stagingItem.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Unsafe installation staging path: $staging"
    }

    Write-Host "Resuming previous installation: $staging"
}

& powershell.exe `
    -NoProfile `
    -ExecutionPolicy Bypass `
    -File $restore `
    -Destination $staging

if ($LASTEXITCODE -ne 0) {
    throw 'Runtime restoration failed.'
}

$installedExe = Join-Path $staging 'app\BGGremlin-TTV.exe'

if (!(Test-Path -LiteralPath $installedExe)) {
    throw 'Restored application executable is missing.'
}

Copy-Item -LiteralPath $exe -Destination $installedExe -Force

Copy-Item `
    -LiteralPath (Join-Path $work 'build-manifest.json') `
    -Destination (Join-Path $staging 'app\build-manifest.json') `
    -Force

if (!(Test-FileIntegrity $installedExe $index.executable_bytes $index.executable_sha256)) {
    throw 'Installed executable failed integrity verification.'
}

$receipt = [ordered]@{
    application = $index.application
    repository_revision = $revision
    runtime_build = $index.runtime_build
    executable_build = $index.executable_build
    executable_sha256 = $index.executable_sha256
    installed_utc = [DateTime]::UtcNow.ToString('o')
    integrity_verified = $true
    local_functional_verification = $false
}

$receipt | ConvertTo-Json |
    Set-Content (Join-Path $staging 'distribution-receipt.json') -Encoding UTF8

if (Test-Path -LiteralPath $Destination) {
    throw "Final installation destination already exists: $Destination"
}

[IO.Directory]::Move($staging, $Destination)

$finalExe = Join-Path $Destination 'app\BGGremlin-TTV.exe'
$finalReceipt = Join-Path $Destination 'distribution-receipt.json'
$finalLauncher = Join-Path $Destination 'Start-TTV.cmd'

if (!(Test-FileIntegrity $finalExe $index.executable_bytes $index.executable_sha256)) {
    throw 'Final installation executable verification failed.'
}

if (!(Test-Path -LiteralPath $finalReceipt -PathType Leaf)) {
    throw 'Final installation receipt is missing.'
}

if (!(Test-Path -LiteralPath $finalLauncher -PathType Leaf)) {
    throw 'Final installation launcher is missing.'
}

if (Test-Path -LiteralPath $staging) {
    throw 'Installation staging directory was not finalized.'
}

Write-Host "PASS: TTV restored to $Destination" -ForegroundColor Green
Write-Host "Launch: $(Join-Path $Destination 'Start-TTV.cmd')"
