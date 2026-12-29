param([int]$Port = 8765, [string]$DataDir = "$PSScriptRoot\..\private-data")
$ErrorActionPreference = "Stop"
$db = Join-Path $DataDir "poc0.db"
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
$env:PYTHONPATH = Join-Path $PSScriptRoot "..\src"
Write-Host "PA-ASES 私人文件庫啟動中… 瀏覽器請開 http://127.0.0.1:$Port/"
python -m pa_ases poc0 serve --db $db --port $Port
