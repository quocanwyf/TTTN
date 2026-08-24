param([string]$OutputDirectory = "C:\Programming\TTTN\backups")
$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$target = Join-Path $OutputDirectory $stamp
New-Item -ItemType Directory -Force -Path $target | Out-Null
docker compose exec -T db pg_dump -U tttn -d tttn -Fc > (Join-Path $target "database.dump")
tar -czf (Join-Path $target "media.tar.gz") -C "C:\Programming\TTTN" data
Get-FileHash (Join-Path $target "database.dump"),(Join-Path $target "media.tar.gz") | ConvertTo-Json | Set-Content (Join-Path $target "checksums.json")
Write-Output $target
