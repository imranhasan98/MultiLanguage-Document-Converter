$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & "$PSScriptRoot\setup.ps1"
}

$hostAddr = "127.0.0.1"
$port = "8000"
if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        if ($_ -match "^HOST=(.+)$") { $hostAddr = $Matches[1].Trim() }
        if ($_ -match "^PORT=(.+)$") { $port = $Matches[1].Trim() }
    }
}

$url = "http://${hostAddr}:${port}"
Write-Host "Starting LinguaFlow v2.0 at $url (API docs: $url/docs)" -ForegroundColor Cyan

Start-Job -ScriptBlock { param($u) Start-Sleep -Seconds 2; Start-Process $u } -ArgumentList $url | Out-Null
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host $hostAddr --port $port --reload
