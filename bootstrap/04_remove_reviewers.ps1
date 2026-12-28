#Requires -Version 5.1
param(
    [Parameter(Mandatory=$true)][hashtable]$Cfg,
    [Parameter(Mandatory=$true)][hashtable]$Ctx,
    [switch]$Execute
)
. (Join-Path $PSScriptRoot "common.ps1")

$programRoot = [IO.Path]::GetFullPath([string]$Cfg.program_root)
$workspace = [string]$Cfg.workspace
$domain = [string]$Cfg.domain
$accounts = @("AESReviewerR1", "AESReviewerR2")
$tasks = @("AES-Reviewer-R1-Keygen", "AES-Reviewer-R2-Keygen",
           "AES-Reviewer-R1-Review", "AES-Reviewer-R2-Review")
$subdirs = @("trust", "review-output", "review-requests", "reviewers", "gate")
$dirs = @($subdirs | ForEach-Object { Join-Path $programRoot $_ })

$plan = @{
    schema_version = 1
    kind = "AES_REVIEWER_GATE_REMOVE_PLAN"
    created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    requires_elevation = $true
    executed = $false
    items = @{
        scheduled_tasks = $tasks
        local_accounts = $accounts
        local_group = "AESReviewers"
        directories = $dirs
        audit_retained = (Join-Path $programRoot "audit")
        workspace_acl_to_restore = "remove deny ACE for AESReviewers on $workspace"
        npm_acl_note = "remove AESReviewers RX ACE from the user npm root if present"
        reviewer_profiles_manual = @("C:\Users\AESReviewerR1", "C:\Users\AESReviewerR2")
        trust_pin_revoked = $true
    }
    how_to_execute = "aes bootstrap-reviewers --remove --confirm-remove (elevated; Owner approval first)"
    claim_ceiling = "TEST_ENV_ONLY"
    host_authenticity_verified = $false
}
$Ctx.RemovePlan = $plan
$Ctx.StageResults["04_remove_reviewers"] = if ($Execute) { "executing" } else { "plan_only" }
if (-not $Execute) { return }

if (-not (Test-Elevated)) { throw "REMOVE_REQUIRES_ELEVATION" }
$removed = @{
    tasks = @()
    accounts = @()
    directories = @()
    workspace_deny_removed = $false
    group_removed = $false
}
foreach ($n in $tasks) {
    $t = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
    if ($t) {
        Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction Stop
        $removed.tasks += $n
    }
}
foreach ($acct in $accounts) {
    $u = Get-LocalUser -Name $acct -ErrorAction SilentlyContinue
    if ($u) {
        Remove-LocalUser -Name $acct -ErrorAction Stop
        $removed.accounts += $acct
    }
}
if (Get-LocalGroup -Name "AESReviewers" -ErrorAction SilentlyContinue) {
    try {
        Remove-LocalGroup -Name "AESReviewers" -ErrorAction Stop
        $removed.group_removed = $true
    } catch {}
}
$rootFull = [IO.Path]::GetFullPath($programRoot).TrimEnd('\')
foreach ($d in $dirs) {
    $full = [IO.Path]::GetFullPath($d)
    if (-not $full.StartsWith($rootFull + [IO.Path]::DirectorySeparatorChar,
                              [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "UNSAFE_REMOVE_PATH:$full"
    }
    if (Test-Path -LiteralPath $full) {
        Remove-Item -LiteralPath $full -Recurse -Force
        $removed.directories += $full
    }
}
if (Test-Path -LiteralPath $workspace) {
    & icacls.exe $workspace /remove:d AESReviewers 2>&1 | Out-Null
    $removed.workspace_deny_removed = ($LASTEXITCODE -eq 0)
}
$Ctx.RemoveResult = @{
    ok = $true
    executed = $true
    removed = $removed
    manual_followups = @("delete C:\Users\AESReviewerR1 and C:\Users\AESReviewerR2 after Owner approval",
                         "remove AESReviewers RX ACE from the npm root if it was added by bootstrap")
}
$Ctx.StageResults["04_remove_reviewers"] = "executed"
