#Requires -Version 5.1
param(
    [Parameter(Mandatory=$true)][hashtable]$Cfg,
    [Parameter(Mandatory=$true)][hashtable]$Ctx
)
. (Join-Path $PSScriptRoot "common.ps1")

$programRoot = [string]$Cfg.program_root
$workspace = [string]$Cfg.workspace
$domain = [string]$Cfg.domain
$python = [string]$Cfg.python_exe
$aesSrc = [string]$Ctx.AesSrc
$trustDir = Join-Path $programRoot "trust\reviewers"
$auditDir = Join-Path $programRoot "audit"
$gateDir = Join-Path $programRoot "gate"
$outBase = Join-Path $programRoot "review-output"

$acctMap = @{}
foreach ($acct in @("AESReviewerR1", "AESReviewerR2")) {
    $u = Get-LocalUser -Name $acct -ErrorAction Stop
    $acctMap[$acct] = @{
        sid = $u.SID.Value
        enabled = [bool]$u.Enabled
        groups = @(Get-AccountGroups -Account $acct -Domain $domain)
        logon_rights = @(Get-ReviewerLogonRights -Account $acct)
    }
}

$tasks = @{}
foreach ($n in @("AES-Reviewer-R1-Keygen", "AES-Reviewer-R2-Keygen",
                 "AES-Reviewer-R1-Review", "AES-Reviewer-R2-Review")) {
    $t = Get-ScheduledTask -TaskName $n -ErrorAction Stop
    $sddl = $null
    $regPath = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\TaskCache\Tree\$n"
    try {
        $props = Get-ItemProperty -LiteralPath $regPath -ErrorAction Stop
        $raw = $props.SD
        if ($raw -is [byte[]]) {
            $rsd = New-Object System.Security.AccessControl.RawSecurityDescriptor($raw, 0)
            $sddl = $rsd.GetSddlForm([System.Security.AccessControl.AccessControlSections]::All)
        } elseif ($null -ne $raw) {
            $sddl = [string]$raw
        }
    } catch { $sddl = $null }
    $tasks[$n] = @{
        task_name = $n
        user_id = [string]$t.Principal.UserId
        logon_type = $t.Principal.LogonType.ToString()
        run_level = $t.Principal.RunLevel.ToString()
        state = $t.State.ToString()
        sddl = $sddl
    }
}

$inputs = @{
    domain = $domain
    elevated_identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    accounts = $acctMap
    tasks = $tasks
    acls = @{
        trust_dir = (Get-AclText $trustDir)
        gate_dir = (Get-AclText $gateDir)
        review_output_r1 = (Get-AclText (Join-Path $outBase "R1"))
        review_output_r2 = (Get-AclText (Join-Path $outBase "R2"))
        audit_dir = (Get-AclText $auditDir)
    }
    workspace_acl = (Get-AclText $workspace)
}
Ensure-Dir $auditDir
$inputsPath = Join-Path $auditDir "readiness-inputs.json"
$receiptPath = Join-Path $auditDir "readiness-receipt.json"
Write-Utf8Json -Path $inputsPath -Obj $inputs -Depth 12

$tool = Join-Path $PSScriptRoot "readiness_tool.py"
if (-not (Test-Path -LiteralPath $tool)) { throw "BOOTSTRAP_ASSET_MISSING:readiness_tool.py" }
& $python -B $tool build --aes-src $aesSrc --program-root $programRoot `
    --workspace $workspace --inputs $inputsPath --out $receiptPath
$ec = $LASTEXITCODE
if (Test-Path -LiteralPath $inputsPath) { Remove-Item -LiteralPath $inputsPath -Force }
if ($ec -ne 0) { throw "READINESS_RECEIPT_NOT_OK:exit=$ec" }
$rec = Read-Utf8Json $receiptPath
if (-not $rec.ok) { throw ("READINESS_RECEIPT_NOT_OK:" + (@($rec.errors) -join ",")) }

$Ctx.ReadinessReceiptPath = $receiptPath
$Ctx.ReadinessReceiptDigest = [string]$rec.receipt_digest
$Ctx.StageResults["03_readiness_and_isolation"] = "ok"
