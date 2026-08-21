param([Parameter(Mandatory=$true)][string]$BackupDirectory)
$ErrorActionPreference = "Stop"
$resolved = (Resolve-Path -LiteralPath $BackupDirectory).Path
if (-not (Test-Path -LiteralPath (Join-Path $resolved "database.dump"))) { throw "Missing database.dump" }
if (-not (Test-Path -LiteralPath (Join-Path $resolved "media.tar.gz"))) { throw "Missing media.tar.gz" }
Write-Warning "Restore overwrites the current tttn database and media. Run only after creating a fresh backup."
docker compose exec -T db dropdb -U tttn --if-exists tttn
docker compose exec -T db createdb -U tttn tttn
Get-Content -AsByteStream -Raw (Join-Path $resolved "database.dump") | docker compose exec -T db pg_restore -U tttn -d tttn --clean --if-exists
tar -xzf (Join-Path $resolved "media.tar.gz") -C "C:\Programming\TTTN"
