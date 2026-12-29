# Read-only AMBP r23 Gate A validation CLI wrapper for the second seat.
$ErrorActionPreference = 'Stop'
$ws = 'C:\Projects\Agent_Workspace\AES_Workspace'
$py = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Join-Path $ws 'AES\src')
Set-Location -LiteralPath (Join-Path $ws 'AES')
& $py -B -m aes r23 ambp-r23
