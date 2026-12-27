$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TicketFile = Join-Path $ProjectRoot "tickets.jsonl"
$BackupDir = Join-Path $ProjectRoot "backups"

if (-not (Test-Path $TicketFile)) {
    throw "Ticket file not found: $TicketFile"
}

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $BackupDir "tickets_$Timestamp.jsonl"

if (Test-Path $BackupFile) {
    throw "Backup already exists: $BackupFile"
}

Copy-Item -LiteralPath $TicketFile -Destination $BackupFile

$OriginalHash = (Get-FileHash -LiteralPath $TicketFile -Algorithm SHA256).Hash
$BackupHash = (Get-FileHash -LiteralPath $BackupFile -Algorithm SHA256).Hash

if ($OriginalHash -ne $BackupHash) {
    Remove-Item -LiteralPath $BackupFile
    throw "Backup verification failed. Original ticket file was not changed."
}

Write-Host "Ticket backup created and verified:" -ForegroundColor Green
Write-Host $BackupFile
Write-Host "SHA256: $BackupHash"
