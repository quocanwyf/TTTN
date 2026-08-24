param(
    [Parameter(Mandatory=$true)][string]$BackupDirectory,
    [string]$DatabaseContainer = "tttn_db",
    [string]$DatabaseName = "tttn",
    [string]$DatabaseUser = "tttn",
    [string]$MediaTargetRoot = "C:\Programming\TTTN",
    [switch]$ConfirmOverwrite
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

if (-not $ConfirmOverwrite) {
    throw "Restore is destructive. Re-run with -ConfirmOverwrite after checking the target container and media root."
}

$resolved = (Resolve-Path -LiteralPath $BackupDirectory).Path
$databaseDump = Join-Path $resolved "database.dump"
$mediaArchive = Join-Path $resolved "media.tar.gz"
$checksumFile = Join-Path $resolved "checksums.json"

if (-not (Test-Path -LiteralPath $databaseDump -PathType Leaf)) { throw "Missing database.dump" }
if (-not (Test-Path -LiteralPath $mediaArchive -PathType Leaf)) { throw "Missing media.tar.gz" }
if (-not (Test-Path -LiteralPath $checksumFile -PathType Leaf)) { throw "Missing checksums.json" }

$checksums = Get-Content -LiteralPath $checksumFile -Raw | ConvertFrom-Json
foreach ($artifact in @($databaseDump, $mediaArchive)) {
    $name = [System.IO.Path]::GetFileName($artifact)
    $expected = $checksums | Where-Object { [System.IO.Path]::GetFileName($_.Path) -eq $name } | Select-Object -First 1
    if (-not $expected) { throw "Missing SHA-256 entry for $name" }
    $actual = (Get-FileHash -LiteralPath $artifact -Algorithm SHA256).Hash
    if ($actual -ne $expected.Hash) { throw "SHA-256 mismatch for $name" }
}

$mediaRoot = [System.IO.Path]::GetFullPath($MediaTargetRoot)
if ([System.IO.Path]::GetPathRoot($mediaRoot) -eq $mediaRoot) {
    throw "MediaTargetRoot cannot be a filesystem root: $mediaRoot"
}
New-Item -ItemType Directory -Force -Path $mediaRoot | Out-Null

$running = docker inspect --format '{{.State.Running}}' $DatabaseContainer 2>$null
if ($LASTEXITCODE -ne 0 -or $running -ne "true") {
    throw "Database container is not running: $DatabaseContainer"
}

Write-Warning "Restore will overwrite database '$DatabaseName' in container '$DatabaseContainer' and extract media under '$mediaRoot'."
docker exec $DatabaseContainer dropdb -U $DatabaseUser --if-exists $DatabaseName
if ($LASTEXITCODE -ne 0) { throw "dropdb failed" }
docker exec $DatabaseContainer createdb -U $DatabaseUser $DatabaseName
if ($LASTEXITCODE -ne 0) { throw "createdb failed" }
Get-Content -LiteralPath $databaseDump -AsByteStream -Raw | docker exec -i $DatabaseContainer pg_restore -U $DatabaseUser -d $DatabaseName --clean --if-exists
if ($LASTEXITCODE -ne 0) { throw "pg_restore failed" }
tar -xzf $mediaArchive -C $mediaRoot
if ($LASTEXITCODE -ne 0) { throw "media restore failed" }

Write-Output "Restore completed: database=$DatabaseContainer/$DatabaseName media=$mediaRoot"
