#requires -Version 5.1
<#
.SYNOPSIS
  Seat 3 (OpenCode) fail-closed, read-only checker launcher.

.DESCRIPTION
  Invokes the pinned OpenCode CLI headlessly with the seat-local isolated
  config, the read-only agent `seat3-readonly`, and model
  opencode-go/deepseek-v4.1-flash. The API key is read only from the
  OPENCODE_API_KEY environment variable and is never written or printed.

  This wrapper is a one-shot process: it does not start a daemon or server.
#>
param(
    [switch]$ShowConfig,
    [string]$RunDir = '',
    [string]$OutDir = '',
    [switch]$AllowMissingKeyForInspection,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Rest
)

$ErrorActionPreference = 'Stop'
$SeatRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ConfigPath = Join-Path $SeatRoot 'opencode.json'
$ExePath = Join-Path $SeatRoot 'vendor\opencode\node_modules\opencode-windows-x64\bin\opencode.exe'
$PkgPath = Join-Path $SeatRoot 'vendor\opencode\node_modules\opencode-windows-x64\package.json'
$RuntimeRoot = Join-Path $SeatRoot 'runtime'
$XdgConfig = Join-Path $RuntimeRoot 'config'
$XdgState = Join-Path $RuntimeRoot 'state'
$XdgCache = Join-Path $RuntimeRoot 'cache'
$XdgData = Join-Path $RuntimeRoot 'data'
$IsoConfigDir = Join-Path $XdgConfig 'opencode'
$IsoConfig = Join-Path $IsoConfigDir 'opencode.json'
$PinnedVersion = '1.19.6'
$PinnedModel = 'deepseek-v4.1-flash'
$ModelRef = 'opencode-go/deepseek-v4.1-flash'
$AgentName = 'seat3-readonly'
$Endpoint = 'https://opencode.ai/inference/go/openai/v1'

function Get-Sha256([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $fs = [System.IO.File]::OpenRead($Path)
        try {
            $bytes = $sha.ComputeHash($fs)
        }
        finally {
            $fs.Dispose()
        }
    }
    finally {
        $sha.Dispose()
    }
    return ([System.BitConverter]::ToString($bytes) -replace '-', '').ToLowerInvariant()
}

function Quote-Arg([string]$Arg) {
    if ([string]::IsNullOrEmpty($Arg)) { return '""' }
    if ($Arg -notmatch '[\s"]') { return $Arg }
    return '"' + ($Arg -replace '(\\*)"', '$1$1\"') + '"'
}

$KeyPresent = -not [string]::IsNullOrWhiteSpace($env:OPENCODE_API_KEY)
$ConfigSha = Get-Sha256 $ConfigPath
$ExeExists = Test-Path -LiteralPath $ExePath -PathType Leaf
$PkgVersion = $null
if (Test-Path -LiteralPath $PkgPath -PathType Leaf) {
    try { $PkgVersion = (Get-Content -LiteralPath $PkgPath -Raw | ConvertFrom-Json).version } catch { $PkgVersion = $null }
}

# Refuse bypass/unsafe flags before doing anything else.
$Forbidden = @('--auto', '--yolo', '--dangerously-skip-permissions', '--permission-mode', 'bypassPermissions', '--agent', '--model')
$RestArray = @()
if ($null -ne $Rest) { $RestArray = @($Rest | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ }) }
foreach ($a in $RestArray) {
    foreach ($f in $Forbidden) {
        if ($a -eq $f -or $a.StartsWith($f + '=')) {
            [Console]::Error.WriteLine("seat3-opencode: forbidden argument refused: $a (fail-closed, exit 2).")
            exit 2
        }
    }
}
if ($RestArray.Count -gt 0) {
    [Console]::Error.WriteLine('seat3-opencode: extra arguments are not accepted; use -RunDir/-OutDir (fail-closed, exit 2).')
    exit 2
}

if ($ShowConfig) {
    $cfg = [ordered]@{
        ok = ($ExeExists -and ($PkgVersion -eq $PinnedVersion) -and ($null -ne $ConfigSha) -and ($KeyPresent -or $AllowMissingKeyForInspection))
        seat_id = 'seat3-opencode'
        read_only_agent = $AgentName
        model = $PinnedModel
        model_ref = $ModelRef
        endpoint = $Endpoint
        opencode_version_pinned = $PinnedVersion
        opencode_version_package = $PkgVersion
        binary = $ExePath
        binary_exists = $ExeExists
        config_path = $ConfigPath
        config_sha256 = $ConfigSha
        opencode_api_key_present = $KeyPresent
        token_source = 'env:OPENCODE_API_KEY'
        secret_value_recorded = $false
        isolated_runtime_root = $RuntimeRoot
        forbidden_flags_refused = $Forbidden
        claim_ceiling = 'TEST_ENV_ONLY'
        host_authenticity_verified = $false
    }
    Write-Output ($cfg | ConvertTo-Json -Depth 6)
    if ($cfg.ok) { exit 0 } else { exit 2 }
}

if (-not $KeyPresent) {
    [Console]::Error.WriteLine('seat3-opencode: OPENCODE_API_KEY is not set; refusing to launch (fail-closed, exit 2).')
    exit 2
}
if (-not $ExeExists) {
    [Console]::Error.WriteLine("seat3-opencode: OpenCode binary missing: $ExePath (exit 2).")
    exit 2
}
if ($PkgVersion -ne $PinnedVersion) {
    [Console]::Error.WriteLine("seat3-opencode: OpenCode package version '$PkgVersion' != pinned '$PinnedVersion' (exit 2).")
    exit 2
}
$rawConfig = Get-Content -LiteralPath $ConfigPath -Raw
if ($env:OPENCODE_API_KEY -and $rawConfig.Contains($env:OPENCODE_API_KEY)) {
    [Console]::Error.WriteLine('seat3-opencode: literal key shape found in config; refusing (exit 2).')
    exit 2
}
if ([string]::IsNullOrWhiteSpace($RunDir)) {
    [Console]::Error.WriteLine('seat3-opencode: -RunDir is required for a headless run (exit 2).')
    exit 2
}
$RunDir = (Resolve-Path -LiteralPath $RunDir).Path
$BriefPath = Join-Path $RunDir 'brief.md'
if (-not (Test-Path -LiteralPath $BriefPath -PathType Leaf)) {
    [Console]::Error.WriteLine("seat3-opencode: brief.md missing in RunDir: $RunDir (exit 2).")
    exit 2
}

New-Item -ItemType Directory -Force -Path $XdgConfig, $XdgState, $XdgCache, $XdgData, $IsoConfigDir | Out-Null
Copy-Item -LiteralPath $ConfigPath -Destination $IsoConfig -Force

# Isolated child environment (inherited by the OpenCode process).
$env:XDG_STATE_HOME = $XdgState
$env:XDG_CACHE_HOME = $XdgCache
$env:XDG_CONFIG_HOME = $XdgConfig
$env:XDG_DATA_HOME = $XdgData
$env:OPENCODE_DISABLE_AUTOUPDATE = '1'
$env:OPENCODE_DISABLE_TELEMETRY = '1'
$env:OPENCODE_DISABLE_MODELS_FETCH = '1'

$Prompt = 'Read brief.md in this workspace and follow it exactly. You are the read-only seat3-opencode checker. Return only the required JSON object.'
$ArgList = @(
    'run',
    '--dir', $RunDir,
    '--agent', $AgentName,
    '--model', $ModelRef,
    '--format', 'json',
    '--print-logs', '--log-level', 'INFO',
    '--pure',
    $Prompt
)
$ArgString = ($ArgList | ForEach-Object { Quote-Arg $_ }) -join ' '

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $ExePath
$psi.Arguments = $ArgString
$psi.WorkingDirectory = $RunDir
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.RedirectStandardInput = $true
$psi.CreateNoWindow = $true
$psi.StandardOutputEncoding = New-Object System.Text.UTF8Encoding($false)
$psi.StandardErrorEncoding = New-Object System.Text.UTF8Encoding($false)

$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
$started = [DateTime]::UtcNow
try {
    if (-not $proc.Start()) {
        [Console]::Error.WriteLine('seat3-opencode: failed to start OpenCode process (exit 2).')
        exit 2
    }
    $proc.StandardInput.Close()
    $outTask = $proc.StandardOutput.ReadToEndAsync()
    $errTask = $proc.StandardError.ReadToEndAsync()
    $proc.WaitForExit()
    $stdout = $outTask.Result
    $stderr = $errTask.Result
    $exitCode = [int]$proc.ExitCode
}
finally {
    if ($null -ne $proc) { $proc.Dispose() }
}
$finished = [DateTime]::UtcNow
$duration = [Math]::Round(($finished - $started).TotalSeconds, 3)

if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = Join-Path $RuntimeRoot ('runs\seat3-' + $finished.ToString('yyyyMMddTHHmmssZ'))
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$stdoutPath = Join-Path $OutDir 'opencode.stdout.txt'
$stderrPath = Join-Path $OutDir 'opencode.stderr.txt'
[System.IO.File]::WriteAllText($stdoutPath, $stdout, (New-Object System.Text.UTF8Encoding($false)))
[System.IO.File]::WriteAllText($stderrPath, $stderr, (New-Object System.Text.UTF8Encoding($false)))

$receipt = [ordered]@{
    schema = 'SWNF_SEAT3_WRAPPER_RECEIPT_V1'
    seat_id = 'seat3-opencode'
    wrapper = 'seat3-opencode.ps1'
    started_at_utc = $started.ToString('yyyy-MM-ddTHH:mm:ssZ')
    finished_at_utc = $finished.ToString('yyyy-MM-ddTHH:mm:ssZ')
    duration_s = $duration
    exit_code = $exitCode
    run_dir = $RunDir
    brief_sha256 = Get-Sha256 $BriefPath
    model_ref = $ModelRef
    model_pinned = $PinnedModel
    agent = $AgentName
    base_url = $Endpoint
    opencode_version = $PinnedVersion
    config_sha256 = Get-Sha256 $IsoConfig
    stdout_path = $stdoutPath
    stderr_path = $stderrPath
    stdout_sha256 = Get-Sha256 $stdoutPath
    stderr_sha256 = Get-Sha256 $stderrPath
    opencode_api_key_present = $KeyPresent
    secret_value_recorded = $false
    argv_non_secret = $ArgList
    claim_ceiling = 'TEST_ENV_ONLY'
    host_authenticity_verified = $false
}
$receiptPath = Join-Path $OutDir 'wrapper-receipt.json'
[System.IO.File]::WriteAllText($receiptPath, (($receipt | ConvertTo-Json -Depth 8) + "`n"), (New-Object System.Text.UTF8Encoding($false)))

[Console]::Out.Write($stdout)
exit $exitCode
