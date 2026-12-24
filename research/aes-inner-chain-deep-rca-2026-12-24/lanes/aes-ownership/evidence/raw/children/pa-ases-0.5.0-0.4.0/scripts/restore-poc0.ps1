param([Parameter(Mandatory=$true)][string]$Backup, [string]$DataDir = "$PSScriptRoot\..\private-data")
$ErrorActionPreference = "Stop"
$env:PYTHONPATH = Join-Path $PSScriptRoot "..\src"
$target = Join-Path $DataDir "poc0-restored.db"
python -m pa_ases poc0 restore --backup $Backup --db $target
Write-Host "已還原到新檔：$target（原庫未覆寫）"
