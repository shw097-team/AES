<#
.SYNOPSIS
    Owner-run helper: opt Orca product telemetry out with user-scope environment variables.

.DESCRIPTION
    Sets DO_NOT_TRACK=1 and ORCA_TELEMETRY_DISABLED=1 at User scope, as documented in
    Orca's Privacy & Telemetry page (evidence/sources/orca-telemetry-excerpt-2026-12-28.md).

    OWNER-RUN ONLY. This script is NOT executed by subagent C, by the profile validator
    or by any trial runner. It does NOT launch, open, focus or modify Orca, does not
    touch ~/.orca or Orca AppData, and writes nothing except the two user-scope
    environment variables through the .NET Environment API.

    Orca must be (re)started by the Owner after this script runs so the new process
    environment is inherited. Also confirm Settings -> Privacy -> "Share anonymous
    usage data" is off, because the stored in-app preference persists across launches
    while these variables only override the launches that inherit them.

.EXAMPLE
    pwsh -NoProfile -File .\enable-telemetry-optout.ps1 -WhatIf
    pwsh -NoProfile -File .\enable-telemetry-optout.ps1
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param()

$telemetryEnv = [ordered]@{
    DO_NOT_TRACK            = '1'
    ORCA_TELEMETRY_DISABLED = '1'
}

Write-Output 'Owner-run telemetry opt-out helper. Orca is NOT launched or modified by this script.'
foreach ($name in $telemetryEnv.Keys) {
    $target = $telemetryEnv[$name]
    $current = [Environment]::GetEnvironmentVariable($name, 'User')
    if ($current -eq $target) {
        Write-Output ("unchanged: {0} (User scope) is already '{1}'" -f $name, $target)
        continue
    }
    $shown = if ($null -eq $current) { '<unset>' } else { $current }
    if ($PSCmdlet.ShouldProcess(("User environment variable {0}" -f $name), ("Set to '{0}'" -f $target))) {
        [Environment]::SetEnvironmentVariable($name, $target, 'User')
        $after = [Environment]::GetEnvironmentVariable($name, 'User')
        Write-Output ("set: {0} (User scope) '{1}' -> '{2}'" -f $name, $shown, $after)
    }
}
Write-Output 'Done. Restart Orca yourself (Owner opens it) so the new environment applies, and confirm Settings -> Privacy.'
