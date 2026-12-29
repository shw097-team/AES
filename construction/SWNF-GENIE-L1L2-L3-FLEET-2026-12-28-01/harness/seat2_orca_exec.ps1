#requires -Version 5.1
<#
  Orca terminal-side executor for the Seat 2 dual-route checker run.
  Orca only presents/dispatches the terminal; Seat 2's read-only CLI wrapper
  remains the actual checker process. Raw output is written to OutDir.
#>
param(
    [Parameter(Mandatory=$true)][string]$RunDir,
    [Parameter(Mandatory=$true)][string]$OutDir,
    [Parameter(Mandatory=$true)][string]$ConfigDir
)
$ErrorActionPreference = 'Stop'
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
$Workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..\..')).Path
$Wrapper = Join-Path $Workspace 'fleet\seat2-claude-code\claude\claude-seat2.ps1'
$PsExe = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$Brief = Join-Path $RunDir 'brief.md'
$Prompt = 'Follow the checker brief appended to your system prompt. Use only your read-only tools to inspect the supplied subject and return only the required JSON object.'
$ArgList = @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Wrapper,
    '-ReadOnly', '-ConfigDir', $ConfigDir,
    '--print', '--output-format', 'json',
    '--model', 'deepseek-v4.1-flash',
    '--max-turns', '20',
    '--tools', 'Read,Glob,Grep',
    '--append-system-prompt-file', $Brief,
    '--no-session-persistence', '--strict-mcp-config',
    $Prompt
)

function Quote-Arg([string]$Arg) {
    if ([string]::IsNullOrEmpty($Arg)) { return '""' }
    if ($Arg -notmatch '[\s"]') { return $Arg }
    return '"' + ($Arg -replace '(\\*)"', '$1$1\"') + '"'
}
$ArgString = ($ArgList | ForEach-Object { Quote-Arg $_ }) -join ' '
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $PsExe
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
$exitCode = 1
try {
    $proc.Start() | Out-Null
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
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$enc = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $OutDir 'stdout.txt'), $stdout, $enc)
[System.IO.File]::WriteAllText((Join-Path $OutDir 'stderr.txt'), $stderr, $enc)
[System.IO.File]::WriteAllText((Join-Path $OutDir 'exit-code.txt'), ([string]$exitCode), $enc)
$receipt = [ordered]@{
    schema = 'SWNF_SEAT2_ORCA_EXEC_RECEIPT_V1'
    started_at_utc = $started.ToString('yyyy-MM-ddTHH:mm:ssZ')
    finished_at_utc = $finished.ToString('yyyy-MM-ddTHH:mm:ssZ')
    duration_s = [Math]::Round(($finished - $started).TotalSeconds, 3)
    exit_code = $exitCode
    run_dir = $RunDir
    config_dir = $ConfigDir
    wrapper = $Wrapper
    argv_non_secret = $ArgList
    brief_sha256 = Get-Sha256 $Brief
    stdout_sha256 = Get-Sha256 (Join-Path $OutDir 'stdout.txt')
    stderr_sha256 = Get-Sha256 (Join-Path $OutDir 'stderr.txt')
    claim_ceiling = 'TEST_ENV_ONLY'
    host_authenticity_verified = $false
}
[System.IO.File]::WriteAllText((Join-Path $OutDir 'exec-receipt.json'), (($receipt | ConvertTo-Json -Depth 8) + "`n"), $enc)
exit $exitCode

