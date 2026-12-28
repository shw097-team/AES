#requires -Version 5.1
<#
  Seat 2 first-show launcher for Orca worker terminals.
  Records non-secret invocation metadata, preserves Orca's Claude hook plugin,
  then forwards to the sealed Seat 2 read-only wrapper.
#>
$ErrorActionPreference = 'Stop'

$SeatRoot = 'C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code'
$LogDir = Join-Path $SeatRoot 'first-show-2026-12-28\dispatch'
$ConfigDir = Join-Path $SeatRoot 'first-show-2026-12-28\claude-profile-orca'
$SystemPromptFile = Join-Path $SeatRoot 'first-show-2026-12-28\brief\seat2-r2-orca-system-prompt.md'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

# Preserve Orca's Claude status/completion hook plugin when Orca passes its dir.
if (-not [string]::IsNullOrWhiteSpace($env:ORCA_CLAUDE_HOOK_PLUGIN_DIR)) {
    $plugin = $env:ORCA_CLAUDE_HOOK_PLUGIN_DIR
    $sep = [IO.Path]::PathSeparator
    $existing = @($env:CLAUDE_CODE_PLUGIN_DIRS -split $sep | Where-Object { $_ })
    if (($existing -notcontains $plugin) -and (Test-Path -LiteralPath (Join-Path $plugin 'hooks\hooks.json') -PathType Leaf)) {
        $existing += $plugin
        $env:CLAUDE_CODE_PLUGIN_DIRS = ($existing -join $sep)
    }
}

$record = [ordered]@{
    recorded_at_utc = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')
    process_id = $PID
    args = @($args)
    env_non_secret = [ordered]@{
        ORCA_CLAUDE_HOOK_PLUGIN_DIR = $env:ORCA_CLAUDE_HOOK_PLUGIN_DIR
        CLAUDE_CODE_PLUGIN_DIRS = $env:CLAUDE_CODE_PLUGIN_DIRS
        ORCA_AGENT_HOOK_PORT = $env:ORCA_AGENT_HOOK_PORT
        ORCA_PANE_KEY = $env:ORCA_PANE_KEY
        ORCA_CLAUDE_USER_CONFIG_DIR = $env:ORCA_CLAUDE_USER_CONFIG_DIR
        ORCA_CLAUDE_INJECTED_CONFIG_DIR = $env:ORCA_CLAUDE_INJECTED_CONFIG_DIR
        OPENCODE_API_KEY_present = -not [string]::IsNullOrWhiteSpace($env:OPENCODE_API_KEY)
    }
    wrapper = (Join-Path $SeatRoot 'claude\claude-seat2.ps1')
    config_dir = $ConfigDir
    appended_system_prompt_file = $SystemPromptFile
}
$record | ConvertTo-Json -Depth 6 | Add-Content -LiteralPath (Join-Path $LogDir 'orca-launch-records.jsonl') -Encoding UTF8

# Invoke the sealed wrapper through a fresh powershell.exe process with the
# read-only profile pinned explicitly by name. This preserves normal PowerShell
# command-line parameter parsing (so Orca's positional prompt is not mistaken
# for the wrapper's optional -ConfigDir value).
$ps = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$wrapper = Join-Path $SeatRoot 'claude\claude-seat2.ps1'
$rest = @($args | Where-Object { $_ -ne '-ReadOnly' })
$forward = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $wrapper, '-ReadOnly', '-ConfigDir', $ConfigDir, '--append-system-prompt-file', $SystemPromptFile) + $rest
& $ps @forward
exit $LASTEXITCODE
