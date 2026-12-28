param(
    [Parameter(Mandatory=$true)][hashtable]$Cfg,
    [Parameter(Mandatory=$true)][hashtable]$Ctx
)
. (Join-Path $PSScriptRoot "common.ps1")

$domain = if ($Cfg.domain) { [string]$Cfg.domain } else { Get-Domain }
$programRoot = [string]$Cfg.program_root
$workspace = [string]$Cfg.workspace
$group = "AESReviewers"
$r1 = "AESReviewerR1"
$r2 = "AESReviewerR2"
$mainAccounts = @($Cfg.main_accounts | Where-Object { $_ } | ForEach-Object { [string]$_ } | Select-Object -Unique)
$reviewerAccounts = @($r1, $r2)

$trustDir = Join-Path $programRoot "trust\reviewers"
$keyBase = Join-Path $programRoot "reviewers"
$outBase = Join-Path $programRoot "review-output"
$reqBase = Join-Path $programRoot "review-requests"
$gateDir = Join-Path $programRoot "gate"
$auditDir = Join-Path $programRoot "audit"

# Minimal reviewer Codex profile (no credentials in the file; the gate injects
# OPENCODE_API_KEY into the reviewer process only).  unified_exec is disabled
# because the Codex CLI Windows sandbox service is not available to a scheduled
# non-app task; the read-only sandbox then executes shells through the legacy
# path.  approval_policy=on-request + approvals_reviewer=auto_review keeps
# read-only commands non-interactive.
$reviewerCodexConfig = @'
model_reasoning_effort = "high"
model = "deepseek-v4.1-flash"
model_provider = "opencode-go"
approval_policy = "on-request"
approvals_reviewer = "auto_review"
sandbox_mode = "read-only"

[features]
unified_exec = false
windows_sandbox_service = false

[model_providers.opencode-go]
name = "OpenCode Go Official Direct"
base_url = "https://opencode.ai/inference/go/openai/v1"
env_key = "OPENCODE_API_KEY"
wire_api = "responses"
'@

$groupExisted = [bool](Get-LocalGroup -Name $group -ErrorAction SilentlyContinue)
if (-not $groupExisted) {
    New-LocalGroup -Name $group -Description "AES r23 reviewers; never Main" | Out-Null
}

$acctRows = @()
foreach ($acct in $reviewerAccounts) {
    $existing = Get-LocalUser -Name $acct -ErrorAction SilentlyContinue
    $created = $false
    if (-not $existing) {
        $bytes = New-Object byte[] 36
        [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
        $plain = ([Convert]::ToBase64String($bytes).Replace("+","A").Replace("/","B").Replace("=","C") + "!a7Z")
        $sec = ConvertTo-SecureString $plain -AsPlainText -Force
        New-LocalUser -Name $acct -Password $sec -FullName $acct `
            -Description "AES r23 separate reviewer principal" `
            -AccountNeverExpires -PasswordNeverExpires | Out-Null
        $sec.Dispose()
        $Ctx.Passwords[$acct] = $plain
        $plain = $null
        $created = $true
        $existing = Get-LocalUser -Name $acct
    }
    if (-not $existing.Enabled) { throw "REVIEWER_ACCOUNT_DISABLED:$acct" }
    Ensure-StandardMembership -Account $acct -Domain $domain -ReviewerGroup $group
    Set-ReviewerLogonRights -Account $acct -Domain $domain
    $u = Get-LocalUser -Name $acct
    $acctRows += @{
        account = $acct
        sid = $u.SID.Value
        enabled = [bool]$u.Enabled
        created_this_run = $created
        groups = @(Get-AccountGroups -Account $acct -Domain $domain)
        logon_rights = @(Get-ReviewerLogonRights -Account $acct)
    }
}

# Directory creation and ACLs.
foreach ($d in @($programRoot, $trustDir, $keyBase, $outBase, $reqBase, $gateDir, $auditDir,
                 (Join-Path $keyBase "R1"), (Join-Path $keyBase "R2"),
                 (Join-Path $keyBase "R1\codex-home"), (Join-Path $keyBase "R2\codex-home"),
                 (Join-Path $outBase "R1"), (Join-Path $outBase "R2"),
                 (Join-Path $reqBase "R1"), (Join-Path $reqBase "R2"))) {
    Ensure-Dir $d
}

$mainRules = @()
foreach ($m in $mainAccounts) { $mainRules += "${m}:(OI)(CI)RX" }
$removes = @($mainAccounts) + $reviewerAccounts | ForEach-Object { "${domain}\$_" }
$removes += @("BUILTIN\Users", "NT AUTHORITY\Authenticated Users", "Everyone")

Grant-ResetAcl -Path $programRoot -Rules (@(
    "NT AUTHORITY\SYSTEM:(OI)(CI)F",
    "BUILTIN\Administrators:(OI)(CI)F"
) + $mainRules) -RemovePrincipals $removes -NoInheritance

Grant-ResetAcl -Path $trustDir -Rules (@(
    "NT AUTHORITY\SYSTEM:(OI)(CI)F",
    "BUILTIN\Administrators:(OI)(CI)F",
    "${domain}\${r1}:(OI)(CI)RX",
    "${domain}\${r2}:(OI)(CI)RX"
) + $mainRules) -RemovePrincipals $removes -NoInheritance

Grant-ResetAcl -Path $gateDir -Rules @(
    "NT AUTHORITY\SYSTEM:(OI)(CI)F",
    "BUILTIN\Administrators:(OI)(CI)F",
    "${domain}\${r1}:(OI)(CI)RX",
    "${domain}\${r2}:(OI)(CI)RX"
) -RemovePrincipals $removes -NoInheritance

Grant-ResetAcl -Path $auditDir -Rules (@(
    "NT AUTHORITY\SYSTEM:(OI)(CI)F",
    "BUILTIN\Administrators:(OI)(CI)F"
) + $mainRules) -RemovePrincipals $removes -NoInheritance

foreach ($pair in @(@($r1, "R1"), @($r2, "R2"))) {
    $acct = $pair[0]; $tag = $pair[1]
    $homeDir = Join-Path $keyBase "$tag\codex-home"
    $outDir = Join-Path $outBase $tag
    $reqDir = Join-Path $reqBase $tag
    Grant-ResetAcl -Path (Join-Path $keyBase $tag) -Rules @(
        "NT AUTHORITY\SYSTEM:(OI)(CI)F",
        "BUILTIN\Administrators:(OI)(CI)F",
        "${domain}\${acct}:(OI)(CI)F"
    ) -RemovePrincipals $removes -NoInheritance
    Grant-ResetAcl -Path $homeDir -Rules @(
        "NT AUTHORITY\SYSTEM:(OI)(CI)F",
        "BUILTIN\Administrators:(OI)(CI)F",
        "${domain}\${acct}:(OI)(CI)F"
    ) -RemovePrincipals $removes -NoInheritance
    $codexConfigPath = Join-Path $homeDir "config.toml"
    [System.IO.File]::WriteAllText($codexConfigPath, ($reviewerCodexConfig + "`n"),
        [System.Text.UTF8Encoding]::new($false))
    & icacls.exe $codexConfigPath /inheritance:r `
        /grant:r "NT AUTHORITY\SYSTEM:F" `
        /grant:r "BUILTIN\Administrators:F" `
        /grant:r "${domain}\${acct}:R" 2>&1 | Out-Null
    Grant-ResetAcl -Path $reqDir -Rules @(
        "NT AUTHORITY\SYSTEM:(OI)(CI)F",
        "BUILTIN\Administrators:(OI)(CI)F",
        "${domain}\${acct}:(OI)(CI)RX"
    ) -RemovePrincipals $removes -NoInheritance
    Grant-ResetAcl -Path $outDir -Rules (@(
        "NT AUTHORITY\SYSTEM:(OI)(CI)F",
        "BUILTIN\Administrators:(OI)(CI)F",
        "${domain}\${acct}:(OI)(CI)F"
    ) + $mainRules) -RemovePrincipals $removes -NoInheritance
}

# Reviewer must not be able to write the candidate workspace.
# Align existing file ACLs inside the reviewer-writable directories once, in
# this same elevated process, so keygen/sign can overwrite their own files
# (no repeated privilege escalation, no password reset, no key regeneration).
$aclResetTargets = @($trustDir, (Join-Path $outBase "R1"), (Join-Path $outBase "R2"))
foreach ($d in $aclResetTargets) {
    $items = @(Get-ChildItem -LiteralPath $d -Force -ErrorAction SilentlyContinue)
    if ($items.Count -gt 0) {
        & icacls.exe (Join-Path $d "*") /reset 2>&1 | Out-Null
    }
}

# Reviewer must not be able to write the candidate workspace.
$wsAcl = Get-AclText $workspace
$workspaceDenyApplied = "already_present"
if ($wsAcl -notmatch 'AESReviewers:[^\r\n]*DENY|AESReviewers:[^\r\n]*\(DENY\)') {
    Deny-GroupWrite -Path $workspace -Group $group `
        -Rights "(OI)(CI)(WD,AD,WEA,WA,DE,DC,WDAC,WO)"
    $workspaceDenyApplied = "applied_this_run"
}

# r23: reviewers execute the protected Appx codex.exe pinned by
# bootstrap-config.json.  The reviewer group no longer receives any ACE on
# the Main-writable npm package tree, and bootstrap never grants one.
$npmAclState = "not_applicable_appx_codex_pinned"

$Ctx.GroupExistedBefore = $groupExisted
$Ctx.ReviewerGroup = $group
$Ctx.Accounts = $acctRows
$Ctx.WorkspaceDenyApplied = $workspaceDenyApplied
$Ctx.NpmAclState = $npmAclState
$Ctx.ProgramRootAcl = Get-AclText $programRoot
$Ctx.TrustAcl = Get-AclText $trustDir
$Ctx.GateAcl = Get-AclText $gateDir
$Ctx.AuditAcl = Get-AclText $auditDir
$Ctx.WorkspaceAcl = Get-AclText $workspace
$Ctx.StageResults["01_accounts_acls"] = "ok"
