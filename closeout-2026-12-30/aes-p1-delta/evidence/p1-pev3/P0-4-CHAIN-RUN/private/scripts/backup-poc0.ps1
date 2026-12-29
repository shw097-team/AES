param([string]$DataDir = "$PSScriptRoot\..\private-data")
$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$env:PYTHONPATH = Join-Path $PSScriptRoot "..\src"
$out = Join-Path $DataDir "backup-$stamp"
python -m pa_ases poc0 backup --db (Join-Path $DataDir "poc0.db") --out $out
Write-Host "備份完成：$out"
