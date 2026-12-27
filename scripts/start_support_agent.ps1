$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

Set-Location $ProjectRoot

Write-Host "`n========== SUPPORT AGENT STARTUP ==========" -ForegroundColor Cyan

if (-not (Test-Path $Python)) {
    throw "Project virtual environment not found: $Python"
}

try {
    $null = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 3
    Write-Host "Ollama connection: OK" -ForegroundColor Green
}
catch {
    throw "Ollama is unavailable. Start Ollama before starting the Support Agent."
}

$ExistingServer = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue

if ($ExistingServer) {
    $ProcessIds = ($ExistingServer | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
    throw "Port 8000 is already occupied by process ID(s): $ProcessIds. No process was stopped."
}

Write-Host "Virtual environment: OK" -ForegroundColor Green
Write-Host "Port 8000: available" -ForegroundColor Green
Write-Host "`nStarting Support Agent..." -ForegroundColor Cyan

& $Python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
