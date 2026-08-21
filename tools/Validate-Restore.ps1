param(
    [Parameter(Mandatory=$true)][string]$BackupDirectory
)

$ErrorActionPreference = "Stop"
$suffix = [Guid]::NewGuid().ToString("N").Substring(0, 8)
$container = "tttn_restore_validation_$suffix"
$tempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
$tempLeaf = "tttn-restore-validation-$suffix"
$tempDirectory = [System.IO.Path]::GetFullPath((Join-Path $tempRoot $tempLeaf))
$containerCreated = $false

if (Test-Path -LiteralPath $tempDirectory) {
    throw "Refusing to reuse validation directory: $tempDirectory"
}

New-Item -ItemType Directory -Path $tempDirectory | Out-Null

try {
    docker run -d --name $container `
        -e POSTGRES_DB=tttn `
        -e POSTGRES_USER=tttn `
        -e POSTGRES_PASSWORD=restore_validation_only `
        pgvector/pgvector:pg16 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Cannot start disposable PostgreSQL container" }
    $containerCreated = $true

    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        docker exec $container pg_isready -U tttn -d tttn *> $null
        if ($LASTEXITCODE -eq 0) {
            $ready = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "Disposable PostgreSQL did not become ready" }

    & (Join-Path $PSScriptRoot "Restore-Demo.ps1") `
        -BackupDirectory $BackupDirectory `
        -DatabaseContainer $container `
        -MediaTargetRoot $tempDirectory `
        -ConfirmOverwrite

    $databaseEvidence = docker exec $container psql -U tttn -d tttn -Atc @"
select 'tables=' || count(*) from information_schema.tables where table_schema='public';
select 'admins=' || count(*) from admin;
select 'cameras=' || count(*) from camera;
"@
    if ($LASTEXITCODE -ne 0) { throw "Cannot query restored database" }

    $restoredData = Join-Path $tempDirectory "data"
    if (-not (Test-Path -LiteralPath $restoredData -PathType Container)) {
        throw "Restored media directory is missing"
    }
    $restoredMediaFiles = (Get-ChildItem -LiteralPath $restoredData -Recurse -File | Measure-Object).Count

    $databaseEvidence
    "restored_media_files=$restoredMediaFiles"
    "isolated_restore=PASS"
}
finally {
    if ($containerCreated -and $container.StartsWith("tttn_restore_validation_")) {
        docker rm -f $container | Out-Null
    }

    $resolvedTemp = [System.IO.Path]::GetFullPath($tempDirectory)
    $isSafeTemp = $resolvedTemp.StartsWith($tempRoot, [System.StringComparison]::OrdinalIgnoreCase) `
        -and (Split-Path -Leaf $resolvedTemp).StartsWith("tttn-restore-validation-")
    if ((Test-Path -LiteralPath $resolvedTemp) -and $isSafeTemp) {
        Remove-Item -LiteralPath $resolvedTemp -Recurse -Force
    }
}
