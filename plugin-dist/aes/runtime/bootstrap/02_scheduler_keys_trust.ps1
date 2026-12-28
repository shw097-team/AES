param(
    [Parameter(Mandatory=$true)][hashtable]$Cfg,
    [Parameter(Mandatory=$true)][hashtable]$Ctx
)
. (Join-Path $PSScriptRoot "common.ps1")

$domain = [string]$Cfg.domain
$programRoot = [string]$Cfg.program_root
$workspace = [string]$Cfg.workspace
$python = [string]$Cfg.python_exe
$codexExe = [string]$Cfg.codex_exe
$codexExeSha = [string]$Cfg.codex_exe_sha256
$trustDir = Join-Path $programRoot "trust\reviewers"
$outBase = Join-Path $programRoot "review-output"
$gateDir = Join-Path $programRoot "gate"
$auditDir = Join-Path $programRoot "audit"
$r1 = "AESReviewerR1"
$r2 = "AESReviewerR2"
$keyNames = @{ R1 = "$r1-r23-20261227"; R2 = "$r2-r23-20261227" }
$defaultProgramRoot = [IO.Path]::GetFullPath((Join-Path $env:ProgramData "AES"))
$nonDefaultRoot = [IO.Path]::GetFullPath($programRoot) -ne $defaultProgramRoot
$rootArg = if ($nonDefaultRoot) { " -ProgramRoot `"$programRoot`"" } else { "" }
$aesSrc = if ($Ctx.AesSrc) { [string]$Ctx.AesSrc } else {
    (Resolve-Path (Join-Path $PSScriptRoot "..\src")).Path
}

# Copy the protected runtime helpers into the guarded gate directory.
foreach ($f in @("keygen_reviewer.ps1", "sign_payload.ps1", "reviewer_task.ps1",
                 "review_runner.py", "gate_verify.py", "gate_identity.py", "run_custody_worker.py",
                 "build_trust_store.py", "run_review_gate.ps1")) {
    $src = Join-Path $PSScriptRoot $f
    if (-not (Test-Path -LiteralPath $src)) { throw "BOOTSTRAP_ASSET_MISSING:$f" }
    Copy-Item -LiteralPath $src -Destination (Join-Path $gateDir $f) -Force
}

$taskDefs = @(
    @{ name = "AES-Reviewer-R1-Keygen"; account = $r1; script = "keygen_reviewer.ps1";
       args = "-Role R1 -Account $r1 -KeyName $($keyNames.R1)$rootArg" },
    @{ name = "AES-Reviewer-R2-Keygen"; account = $r2; script = "keygen_reviewer.ps1";
       args = "-Role R2 -Account $r2 -KeyName $($keyNames.R2)$rootArg" },
    @{ name = "AES-Reviewer-R1-Review"; account = $r1; script = "reviewer_task.ps1";
       args = "-Role R1$rootArg" },
    @{ name = "AES-Reviewer-R2-Review"; account = $r2; script = "reviewer_task.ps1";
       args = "-Role R2$rootArg" }
)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew

function Get-ReviewerPassword([string]$account) {
    if ($Ctx.Passwords.ContainsKey($account) -and $Ctx.Passwords[$account]) {
        return [string]$Ctx.Passwords[$account]
    }
    # Only safe before any key material exists. A password reset after keygen
    # would invalidate the scheduler credential and is forbidden by policy.
    $pub = Join-Path $outBase ("R1\public-key.json")
    $pub2 = Join-Path $outBase ("R2\public-key.json")
    if ((Test-Path -LiteralPath $pub) -or (Test-Path -LiteralPath $pub2) -or (Test-Path -LiteralPath (Join-Path $trustDir "trust-store.json"))) {
        throw "PASSWORD_UNAVAILABLE_AFTER_KEYGEN_TASK_MISSING:$account"
    }
    $bytes = New-Object byte[] 36
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $plain = ([Convert]::ToBase64String($bytes).Replace("+","A").Replace("/","B").Replace("=","C") + "!a7Z")
    $sec = ConvertTo-SecureString $plain -AsPlainText -Force
    Set-LocalUser -Name $account -Password $sec -PasswordNeverExpires $true
    $sec.Dispose()
    $Ctx.Passwords[$account] = $plain
    $Ctx.PasswordResetBeforeKeygen = $true
    return $plain
}

function Test-TaskMatches($task, [hashtable]$def) {
    if (-not $task) { return $false }
    $user = [string]$task.Principal.UserId
    if (($user -split '\\')[-1] -ine $def.account) { return $false }
    if ($task.Principal.LogonType.ToString() -ne "Password") { return $false }
    if ($task.Principal.RunLevel.ToString() -ne "Limited") { return $false }
    $act = $task.Actions | Select-Object -First 1
    if (-not $act) { return $false }
    if ([IO.Path]::GetFileName([string]$act.Execute) -notmatch '^powershell(\.exe)?$') { return $false }
    $arg = [string]$act.Arguments
    if ($arg -notmatch [regex]::Escape($def.script)) { return $false }
    if ($arg -notmatch ("-Role\s+" + [regex]::Escape($def.args.Split(' ')[1]))) { return $false }
    if ($def.script -eq "keygen_reviewer.ps1") {
        if ($arg -notmatch [regex]::Escape($def.account)) { return $false }
    }
    if ($nonDefaultRoot -and $arg -notmatch [regex]::Escape($programRoot)) { return $false }
    return $true
}

$taskRows = @()
foreach ($def in $taskDefs) {
    $task = $null
    try { $task = Get-ScheduledTask -TaskName $def.name -ErrorAction Stop } catch {}
    if ($task) {
        if (-not (Test-TaskMatches $task $def)) {
            throw "BOOTSTRAP_TASK_CONFIGURATION_MISMATCH:$($def.name)"
        }
        $taskRows += @{
            task_name = $def.name; account = $def.account;
            action = "verified_existing"; logon_type = $task.Principal.LogonType.ToString();
            run_level = $task.Principal.RunLevel.ToString();
            execute = [string]$task.Actions[0].Execute;
            arguments = [string]$task.Actions[0].Arguments
        }
        continue
    }
    $pw = Get-ReviewerPassword $def.account
    $action = New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument ("-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $gateDir $def.script)`" $($def.args)") `
        -WorkingDirectory $gateDir
    Register-ScheduledTask -TaskName $def.name -Action $action -Settings $settings `
        -User "${domain}\${def.account}" -Password $pw -RunLevel Limited -Force | Out-Null
    $Ctx.Passwords[$def.account] = $null
    $taskRows += @{
        task_name = $def.name; account = $def.account;
        action = "created"; logon_type = "Password"; run_level = "Limited";
        execute = "powershell.exe"; arguments = $action.Arguments
    }
}
$Ctx.Passwords.Clear()

# Write configuration consumed by reviewer tasks and doctor.
$configDoc = @{
    schema_version = 2
    kind = "AES_REVIEWER_BOOTSTRAP_CONFIG"
    created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    workspace = $workspace
    program_root = $programRoot
    domain = $domain
    credential_mode = "Password"
    python_exe = $python
    runtime_kind = "APPX_CODEX_EXE"
    codex_exe = $codexExe
    codex_exe_sha256 = $codexExeSha
    codex_package_full_name = if ($codexExe -match 'OpenAI\.Codex_[^\\]+') { $Matches[0] } else { "" }
    accounts = @{ R1 = $r1; R2 = $r2 }
    key_names = $keyNames
    task_names = @{
        R1Keygen = "AES-Reviewer-R1-Keygen"; R2Keygen = "AES-Reviewer-R2-Keygen";
        R1Review = "AES-Reviewer-R1-Review"; R2Review = "AES-Reviewer-R2-Review"
    }
    claim_ceiling = "TEST_ENV_ONLY"
    host_authenticity_verified = $false
}
Write-Utf8Json -Path (Join-Path $trustDir "bootstrap-config.json") -Obj $configDoc

function Invoke-KeygenTask([string]$role, [string]$account) {
    $outDir = Join-Path $outBase $role
    $pub = Join-Path $outDir "public-key.json"
    $bad = Join-Path $outDir "keygen-error.json"
    $backup = Join-Path $outDir "public-key.prev.json"
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
    $hadBefore = Test-Path -LiteralPath $pub
    $beforeThumb = $null
    if ($hadBefore) {
        $beforeDoc = Read-Utf8Json $pub
        $beforeThumb = [string]$beforeDoc.key_thumbprint
        Move-Item -LiteralPath $pub -Destination $backup -Force
    }
    if (Test-Path -LiteralPath $bad) { Remove-Item -LiteralPath $bad -Force }
    & schtasks.exe /Run /TN "AES-Reviewer-$role-Keygen" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "KEYGEN_TASK_RUN_FAILED:${role}:$LASTEXITCODE" }
    $deadline = (Get-Date).AddSeconds(180)
    $ok = $false
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $pub) { $ok = $true; break }
        if (Test-Path -LiteralPath $bad) {
            $msg = Get-Content -LiteralPath $bad -Raw -Encoding UTF8
            if ($hadBefore) { Move-Item -LiteralPath $backup -Destination $pub -Force }
            throw "KEYGEN_TASK_FAILED:${role}:$msg"
        }
        Start-Sleep -Milliseconds 400
    }
    if (-not $ok) {
        if ($hadBefore) { Move-Item -LiteralPath $backup -Destination $pub -Force }
        throw "KEYGEN_TASK_TIMEOUT:$role"
    }
    $doc = Read-Utf8Json $pub
    if ($doc.ok -eq $false -or $doc.private_export_denied -ne $true -or $doc.non_exportable -ne $true) {
        throw "KEYGEN_PROOF_INVALID:$role"
    }
    if ($hadBefore -and $beforeThumb -ne $doc.key_thumbprint) {
        throw "KEY_THUMBPRINT_CHANGED_DURING_IDEMPOTENT_RERUN:$role"
    }
    if (Test-Path -LiteralPath $backup) { Remove-Item -LiteralPath $backup -Force }
    return @{
        role = $role; account = $account; thumbprint = [string]$doc.key_thumbprint;
        key_name = [string]$doc.key_name; key_reused = [bool]$doc.key_reused;
        private_export_denied = [bool]$doc.private_export_denied;
        non_exportable = [bool]$doc.non_exportable;
        before_thumbprint = $beforeThumb;
        had_prior_public_key = $hadBefore;
        public_key_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $pub).Hash.ToLowerInvariant()
    }
}

$k1 = Invoke-KeygenTask "R1" $r1
$k2 = Invoke-KeygenTask "R2" $r2

$sid1 = (Get-LocalUser -Name $r1).SID.Value
$sid2 = (Get-LocalUser -Name $r2).SID.Value
$trustFile = Join-Path $trustDir "trust-store.json"
$pinFile = Join-Path $trustDir "trust-store.pin.json"
$trustReceipt = Join-Path $auditDir "trust-store-operation.json"
$trustExists = Test-Path -LiteralPath $trustFile
$pinExists = Test-Path -LiteralPath $pinFile
if ($trustExists -and -not $pinExists -or (-not $trustExists -and $pinExists)) {
    throw "TRUST_STORE_PARTIAL_STATE"
}
$buildArgs = @("--output-root", $outBase, "--trust-out", $trustFile,
               "--pin-out", $pinFile, "--receipt-out", $trustReceipt,
               "--domain", $domain, "--r1-sid", $sid1, "--r2-sid", $sid2,
               "--aes-src", $aesSrc)
$verifyOnly = $trustExists
if ($verifyOnly) { $buildArgs += "--verify-only" }
& $python -B (Join-Path $gateDir "build_trust_store.py") @buildArgs | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "TRUST_STORE_VERIFY_OR_BUILD_FAILED:exit=$LASTEXITCODE"
}
$operation = Read-Utf8Json $trustReceipt
$Ctx.TrustStoreReused = $verifyOnly
$Ctx.TrustStoreOperation = $operation
$Ctx.Tasks = $taskRows
$Ctx.Keygen = @{ R1 = $k1; R2 = $k2 }
$Ctx.ConfigPath = (Join-Path $trustDir "bootstrap-config.json").ToString()
$Ctx.StageResults["02_scheduler_keys_trust"] = if ($verifyOnly) { "reused_existing_trust_and_keys" } else { "created_keys_and_trust" }
