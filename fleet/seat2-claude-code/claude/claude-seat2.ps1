#requires -Version 5.1
<#
.SYNOPSIS
  Seat 2 (Claude Code) fail-closed launcher for OpenCode Go.

.DESCRIPTION
  Maps OPENCODE_API_KEY from the user environment into the Claude Code child
  process only. No credential is stored in this repository or printed.
  Uses the seat-local profile directories by default; -UseUserProfile opts out.

.PARAMETER ReadOnly
  Use the read-only profile and its read-only settings.

.PARAMETER ShowConfig
  Print the resolved non-secret configuration as JSON and exit.

.PARAMETER UseUserProfile
  Do not point CLAUDE_CONFIG_DIR at a seat-local profile directory.

.PARAMETER Rest
  Remaining arguments are forwarded to Claude Code unchanged.
#>
param(
    [switch]$ReadOnly,
    [switch]$ShowConfig,
    [switch]$UseUserProfile,
    [string]$ConfigDir = '',

    # Bridge parameters for short Claude Code flags that would otherwise be
    # captured or rejected by PowerShell parameter/common-parameter binding.
    [switch]$p,
    [switch]$v,
    [switch]$d,
    [switch]$r,
    [switch]$w,

    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Rest
)

$Endpoint = 'https://opencode.ai/inference/go/anthropic'
$PinnedModel = 'deepseek-v4.1-flash'

$SeatRoot = $PSScriptRoot
if ([string]::IsNullOrEmpty($SeatRoot)) {
    $SeatRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
}

$ProfileName = 'profile'
if ($ReadOnly) {
    $ProfileName = 'profile-readonly'
}
if ($UseUserProfile) {
    $ProfileName = 'user'
}

$EffectiveConfigDir = $null
if (-not $UseUserProfile) {
    if (-not [string]::IsNullOrWhiteSpace($ConfigDir)) {
        $EffectiveConfigDir = $ConfigDir
    } elseif ($ReadOnly) {
        $EffectiveConfigDir = Join-Path $SeatRoot 'profile-readonly'
    } else {
        $EffectiveConfigDir = Join-Path $SeatRoot 'profile'
    }
}

$SettingsPath = $null
if ($null -ne $EffectiveConfigDir) {
    $SettingsPath = Join-Path $EffectiveConfigDir 'settings.json'
}

# Locate Claude Code. The npm claude.cmd shim is the default; claude.exe is
# accepted from PATH or from the npm package bin directory as a fallback.
$ClaudeCandidates = New-Object System.Collections.Generic.List[string]
$ClaudeCandidates.Add('C:\Users\user\AppData\Roaming\npm\claude.cmd')
if (-not [string]::IsNullOrEmpty($env:APPDATA)) {
    $ClaudeCandidates.Add((Join-Path $env:APPDATA 'npm\claude.cmd'))
}
foreach ($Name in @('claude.cmd', 'claude.exe')) {
    $Cmd = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -ne $Cmd -and -not [string]::IsNullOrEmpty($Cmd.Source)) {
        $ClaudeCandidates.Add($Cmd.Source)
    }
}
if (-not [string]::IsNullOrEmpty($env:APPDATA)) {
    $ClaudeCandidates.Add((Join-Path $env:APPDATA 'npm\node_modules\@anthropic-ai\claude-code\bin\claude.exe'))
}

$ClaudeBinary = $null
foreach ($Candidate in $ClaudeCandidates) {
    if (-not [string]::IsNullOrWhiteSpace($Candidate) -and (Test-Path -LiteralPath $Candidate -PathType Leaf)) {
        $ClaudeBinary = (Resolve-Path -LiteralPath $Candidate).Path
        break
    }
}

# Non-secret process environment. The auth token is intentionally absent here.
$NonSecretEnv = [ordered]@{
    'ANTHROPIC_BASE_URL' = $Endpoint
    'ANTHROPIC_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_OPUS_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_SONNET_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_HAIKU_MODEL' = $PinnedModel
    'CLAUDE_CODE_SUBAGENT_MODEL' = $PinnedModel
    'ANTHROPIC_SMALL_FAST_MODEL' = $PinnedModel
    'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC' = '1'
    'DISABLE_TELEMETRY' = '1'
    'DISABLE_ERROR_REPORTING' = '1'
    'DISABLE_AUTOUPDATER' = '1'
    'DISABLE_BUG_COMMAND' = '1'
    'API_TIMEOUT_MS' = '600000'
}
if ($null -ne $EffectiveConfigDir) {
    $NonSecretEnv['CLAUDE_CONFIG_DIR'] = $EffectiveConfigDir
}

$ModelPins = [ordered]@{
    'model' = $PinnedModel
    'ANTHROPIC_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_OPUS_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_SONNET_MODEL' = $PinnedModel
    'ANTHROPIC_DEFAULT_HAIKU_MODEL' = $PinnedModel
    'CLAUDE_CODE_SUBAGENT_MODEL' = $PinnedModel
    'ANTHROPIC_SMALL_FAST_MODEL' = $PinnedModel
}

$ApiKey = $env:OPENCODE_API_KEY
$HasKey = -not [string]::IsNullOrWhiteSpace($ApiKey)

function New-SeatConfig {
    param(
        [bool]$Ok,
        [bool]$TokenExported,
        [string]$ErrorMessage
    )

    $Config = [ordered]@{
        ok = $Ok
        read_only = [bool]$ReadOnly
        use_user_profile = [bool]$UseUserProfile
        profile = $ProfileName
        config_dir = $EffectiveConfigDir
        settings_path = $SettingsPath
        settings_path_exists = $(if ($null -ne $SettingsPath) { Test-Path -LiteralPath $SettingsPath -PathType Leaf } else { $false })
        claude_binary = $ClaudeBinary
        claude_binary_found = [bool]($null -ne $ClaudeBinary)
        endpoint = $Endpoint
        model = $PinnedModel
        model_pins = $ModelPins
        env = $NonSecretEnv
        token_source = 'env:OPENCODE_API_KEY'
        token_exported = $TokenExported
    }
    if (-not [string]::IsNullOrEmpty($ErrorMessage)) {
        $Config['error'] = $ErrorMessage
    }
    return $Config
}

if ($ShowConfig) {
    if ($HasKey) {
        $Resolved = New-SeatConfig -Ok $true -TokenExported $true -ErrorMessage ''
        Write-Output ($Resolved | ConvertTo-Json -Depth 6)
        exit 0
    }
    $Resolved = New-SeatConfig -Ok $false -TokenExported $false -ErrorMessage 'OPENCODE_API_KEY is not set'
    Write-Output ($Resolved | ConvertTo-Json -Depth 6)
    exit 2
}

if (-not $HasKey) {
    [Console]::Error.WriteLine('claude-seat2: OPENCODE_API_KEY is not set; refusing to launch (fail-closed, exit 2).')
    exit 2
}

if ($null -eq $ClaudeBinary) {
    [Console]::Error.WriteLine('claude-seat2: Claude Code binary not found (claude.cmd or claude.exe); refusing to launch (exit 2).')
    exit 2
}

if (-not $UseUserProfile) {
    if (-not (Test-Path -LiteralPath $SettingsPath -PathType Leaf)) {
        [Console]::Error.WriteLine('claude-seat2: seat profile settings.json is missing; refusing to launch (exit 2).')
        exit 2
    }
}

# Reassemble short flags captured by PowerShell (including common-parameter
# collisions such as --verbose) ahead of the untouched forwarded arguments.
$ForwardArgs = New-Object System.Collections.Generic.List[string]
if ($p) { $ForwardArgs.Add('-p') }
if ($v) { $ForwardArgs.Add('-v') }
if ($d) { $ForwardArgs.Add('-d') }
if ($r) { $ForwardArgs.Add('-r') }
if ($w) { $ForwardArgs.Add('-w') }
if ($PSBoundParameters.ContainsKey('Verbose') -and [bool]$PSBoundParameters['Verbose']) { $ForwardArgs.Add('--verbose') }
if ($PSBoundParameters.ContainsKey('Debug') -and [bool]$PSBoundParameters['Debug']) { $ForwardArgs.Add('--debug') }
if ($null -ne $Rest) {
    foreach ($Arg in @($Rest)) {
        if ($null -ne $Arg) {
            $ForwardArgs.Add([string]$Arg)
        }
    }
}
$ForwardArray = $ForwardArgs.ToArray()

$PreviousApiKeyEnv = $env:ANTHROPIC_API_KEY
$PreviousOauthEnv = $env:CLAUDE_CODE_OAUTH_TOKEN
$ExitCode = 1

try {
    # Avoid wrong-auth sources in the child process only.
    $env:ANTHROPIC_API_KEY = $null
    $env:CLAUDE_CODE_OAUTH_TOKEN = $null

    foreach ($Name in @($NonSecretEnv.Keys)) {
        Set-Item -LiteralPath ('Env:' + [string]$Name) -Value ([string]$NonSecretEnv[$Name])
    }
    if ($UseUserProfile) {
        $env:CLAUDE_CONFIG_DIR = $null
    }

    # In-process only: never written to disk, never printed.
    $env:ANTHROPIC_AUTH_TOKEN = $ApiKey

    & $ClaudeBinary @ForwardArray
    if ($null -ne $LASTEXITCODE) {
        $ExitCode = [int]$LASTEXITCODE
    } else {
        $ExitCode = 0
    }
}
finally {
    # Do not leave the mapped credential in a caller's process environment.
    $env:ANTHROPIC_AUTH_TOKEN = $null
    $env:ANTHROPIC_API_KEY = $PreviousApiKeyEnv
    $env:CLAUDE_CODE_OAUTH_TOKEN = $PreviousOauthEnv
}

exit $ExitCode
