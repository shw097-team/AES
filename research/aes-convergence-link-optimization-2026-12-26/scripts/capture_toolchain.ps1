param(
  [string]$RunDir = (Split-Path -Parent $PSScriptRoot),
  [string]$Workspace = 'C:\Projects\Agent_Workspace\AES_Workspace'
)
$ErrorActionPreference = 'Stop'
$plugin = Join-Path $Workspace 'codex-local-plugins\fullstack-v112-20261226'
$outDir = Join-Path $RunDir 'evidence\toolchain'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function Invoke-Capture([string]$Name, [string[]]$Arguments) {
  $stdout = Join-Path $outDir ($Name + '.stdout.txt')
  $stderr = Join-Path $outDir ($Name + '.stderr.txt')
  & python -B @Arguments 1> $stdout 2> $stderr
  $code = $LASTEXITCODE
  $text = if (Test-Path $stdout) { Get-Content -LiteralPath $stdout -Raw -Encoding UTF8 } else { '' }
  $err = if (Test-Path $stderr) { Get-Content -LiteralPath $stderr -Raw -Encoding UTF8 } else { '' }
  [ordered]@{
    argv = @('python','-B') + $Arguments
    exit_code = $code
    stdout_sha256 = if (Test-Path $stdout) { (Get-FileHash -LiteralPath $stdout -Algorithm SHA256).Hash.ToLower() } else { $null }
    stderr_sha256 = if (Test-Path $stderr) { (Get-FileHash -LiteralPath $stderr -Algorithm SHA256).Hash.ToLower() } else { $null }
    stdout_bytes = if (Test-Path $stdout) { (Get-Item -LiteralPath $stdout).Length } else { 0 }
    stderr_bytes = if (Test-Path $stderr) { (Get-Item -LiteralPath $stderr).Length } else { 0 }
    parse_ok = $null
    parsed = $null
  }
}

$records = @()
$aesCli = Join-Path $plugin 'aes\scripts\aes_cli.py'
$ckrsCli = Join-Path $plugin 'ckrs\scripts\ckrs.py'
$paCompiler = Join-Path $plugin 'pa-ases-blueprint-compiler\scripts\pa_ases_cli.py'
$paFde = Join-Path $plugin 'pa-ases-fde-stack\scripts\pa_ases_cli.py'

$defs = @(
  @('aes-version', @($aesCli,'version')),
  @('aes-doctor', @($aesCli,'doctor','--root',(Join-Path $plugin 'aes\runtime'),'--ckrs-root',(Join-Path $plugin 'ckrs'))),
  @('ckrs-version', @($ckrsCli,'version')),
  @('ckrs-capabilities', @($ckrsCli,'capabilities')),
  @('pa-compiler-version', @($paCompiler,'--version')),
  @('pa-fde-version', @($paFde,'--version'))
)
foreach ($d in $defs) {
  $r = Invoke-Capture $d[0] $d[1]
  $path = Join-Path $outDir ($d[0] + '.stdout.txt')
  if ((Test-Path $path) -and $r.exit_code -eq 0) {
    try { $r.parsed = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json; $r.parse_ok = $true } catch { $r.parse_ok = $false }
  }
  $records += $r
}

$snapDir = Join-Path $RunDir 'evidence\snapshot'
New-Item -ItemType Directory -Force -Path $snapDir | Out-Null
$hashTargets = @(
  'source\AUDIT\AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md',
  'research\aes-convergence-link-optimization-2026-12-26\GOAL.md',
  'research\aes-convergence-link-optimization-2026-12-26\PLAN.md',
  'research\aes-convergence-link-optimization-2026-12-26\TASKS.md',
  'research\aes-convergence-link-optimization-2026-12-26\control\authorized-scope.json'
)
$hashes = foreach ($rel in $hashTargets) {
  $p = Join-Path $Workspace $rel
  if (Test-Path -LiteralPath $p) {
    $i = Get-Item -LiteralPath $p
    [ordered]@{ path=$rel.Replace('\','/'); bytes=$i.Length; sha256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower(); mtime=$i.LastWriteTime.ToString('o') }
  } else { [ordered]@{ path=$rel.Replace('\','/'); missing=$true } }
}

$repos = @{}
$oldEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
foreach ($name in @('AES','AES-CKRS','AES-PA-ASES')) {
  $rp = Join-Path $Workspace $name
  $head = (& git -C $rp rev-parse HEAD 2>$null)
  $branch = (& git -C $rp branch --show-current 2>$null)
  $status = @(& git -C $rp status --porcelain 2>$null)
  $remote = (& git -C $rp remote get-url origin 2>$null)
  $repos[$name] = [ordered]@{head=$head; branch=$branch; clean=($status.Count -eq 0); dirty_lines=$status.Count; origin=$remote}
}
$ErrorActionPreference = $oldEap

$now = Get-Date
$sessionRoot = Join-Path $env:USERPROFILE '.codex\sessions\2026\12\26'
$active = @()
if (Test-Path $sessionRoot) {
  $active = Get-ChildItem -LiteralPath $sessionRoot -File | Where-Object { ($now - $_.LastWriteTime).TotalSeconds -lt 180 } |
    Sort-Object LastWriteTime -Descending |
    ForEach-Object { [ordered]@{name=$_.Name; bytes=$_.Length; mtime=$_.LastWriteTime.ToString('o'); age_sec=[math]::Round(($now-$_.LastWriteTime).TotalSeconds,1)} }
}

$receipt = [ordered]@{
  captured_at = $now.ToString('o')
  workspace = $Workspace
  plugin_root = $plugin
  toolchain = $records
  input_hashes = @($hashes)
  repos = $repos
  active_session_writers_180s = @($active)
  limitation = 'local structural readbacks only; no host attestation, semantic truth or formal qualification'
}
$receipt | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $outDir 'toolchain-and-snapshot.json') -Encoding UTF8
Write-Output (Join-Path $outDir 'toolchain-and-snapshot.json')
