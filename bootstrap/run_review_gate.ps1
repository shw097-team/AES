#Requires -Version 7.0
param(
    [Parameter(Mandatory=$true)][string]$RunId,
    [int]$TimeoutSeconds = 1800,
    [string]$ProgramRoot,
    [string]$Workspace,
    [string]$FreezeFile,
    [string]$ArchiveRoot
)
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
if (-not $ProgramRoot) { $ProgramRoot = Join-Path $env:ProgramData "AES" }
$auditDir = Join-Path $ProgramRoot "audit"
$requestBase = Join-Path $ProgramRoot "review-requests"
$outBase = Join-Path $ProgramRoot "review-output"
$trustDir = Join-Path $ProgramRoot "trust\reviewers"
$trustStore = Join-Path $trustDir "trust-store.json"
$trustPin = Join-Path $trustDir "trust-store.pin.json"
$bootstrapCfg = Join-Path $trustDir "bootstrap-config.json"
if (-not $ArchiveRoot) { $ArchiveRoot = Join-Path $ProgramRoot "review-archive" }
$domain = $env:COMPUTERNAME
$logPath = Join-Path $auditDir "review-gate-$RunId.log"
$receiptPath = Join-Path $auditDir "review-gate-$RunId.json"
$gateDir = Join-Path $ProgramRoot "gate"
$verifyScript = Join-Path $gateDir "gate_verify.py"
New-Item -ItemType Directory -Force -Path $auditDir | Out-Null

function Log([string]$msg) {
    $line = "[{0}] {1}" -f (Get-Date).ToUniversalTime().ToString("o"), $msg
    Add-Content -LiteralPath $logPath -Value $line -Encoding UTF8
}

function Sha256([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

function Write-GateReceipt($Doc) {
    $tmp = "$receiptPath.tmp-$PID"
    [System.IO.File]::WriteAllText(
        $tmp, (($Doc | ConvertTo-Json -Depth 20) + "`n"),
        [System.Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmp -Destination $receiptPath -Force
}

function New-ReviewPipe([string]$role, [string]$account, [string]$runId) {
    $pipeName = "AESReviewGate-$runId-$role"
    $sec = [System.IO.Pipes.PipeSecurity]::new()
    $sec.SetAccessRuleProtection($true, $false)
    foreach ($who in @("NT AUTHORITY\SYSTEM", "BUILTIN\Administrators")) {
        $sid = [System.Security.Principal.NTAccount]::new($who)
        $sec.AddAccessRule([System.IO.Pipes.PipeAccessRule]::new(
            $sid, [System.IO.Pipes.PipeAccessRights]::FullControl,
            [System.Security.AccessControl.AccessControlType]::Allow))
    }
    $rsid = [System.Security.Principal.NTAccount]::new("${domain}\${account}")
    $sec.AddAccessRule([System.IO.Pipes.PipeAccessRule]::new(
        $rsid, [System.IO.Pipes.PipeAccessRights]::Read,
        [System.Security.AccessControl.AccessControlType]::Allow))
    return [System.IO.Pipes.NamedPipeServerStreamAcl]::Create(
        $pipeName,
        [System.IO.Pipes.PipeDirection]::Out,
        1,
        [System.IO.Pipes.PipeTransmissionMode]::Byte,
        [System.IO.Pipes.PipeOptions]::None,
        4096,
        4096,
        $sec,
        [System.IO.HandleInheritability]::None,
        [System.IO.Pipes.PipeAccessRights]::ReadData
    )
}

function Wait-FileForRun([string]$path, [string]$runId, [int]$timeoutSec) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (Test-Path -LiteralPath $path) {
            try {
                $doc = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($doc.run_id -eq $runId) { return $doc }
            } catch {}
        }
        Start-Sleep -Seconds 2
    }
    return $null
}

function Copy-RoleArchive([string]$role, [string]$runId, [string]$sourceDir) {
    $dest = Join-Path (Join-Path $ArchiveRoot $runId) $role
    if (Test-Path -LiteralPath $dest) { throw "ARCHIVE_COLLISION:$dest" }
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    $files = @()
    $names = @("runner-receipt.json", "verdict.json", "write-probe-receipt.json",
               "write-probe.stdout.jsonl", "write-probe.stderr.txt",
               "review.stdout.jsonl", "review.stderr.txt", "runner-failure.json",
               "task-error.json", "public-key.json")
    foreach ($name in $names) {
        $src = Join-Path $sourceDir $name
        if (Test-Path -LiteralPath $src) {
            $dst = Join-Path $dest $name
            Copy-Item -LiteralPath $src -Destination $dst -Force
            $files += @{
                name = $name
                sha256 = (Sha256 $dst)
                bytes = (Get-Item -LiteralPath $dst).Length
                original_matches_archive = ((Sha256 $src) -eq (Sha256 $dst))
            }
        }
    }
    foreach ($roll in @(Get-ChildItem -LiteralPath $sourceDir -File -Filter "review-rollout-*.jsonl" -ErrorAction SilentlyContinue)) {
        $dst = Join-Path $dest $roll.Name
        Copy-Item -LiteralPath $roll.FullName -Destination $dst -Force
        $files += @{
            name = $roll.Name
            sha256 = (Sha256 $dst)
            bytes = (Get-Item -LiteralPath $dst).Length
            original_matches_archive = ((Sha256 $roll.FullName) -eq (Sha256 $dst))
        }
    }
    return @{ path = $dest; files = $files }
}

function Invoke-GateVerifier([string]$role, [string]$runId, [string]$archiveDir,
                             [string]$subject, [int]$fileCount,
                             [string]$codexExe, [string]$codexSha) {
    $vPath = Join-Path $archiveDir "verdict.json"
    $rPath = Join-Path $archiveDir "runner-receipt.json"
    $vOut = Join-Path $auditDir "review-gate-$runId-$role-verification.json"
    $raw = & $python -B $verifyScript `
        --role $role --run-id $runId `
        --verdict $vPath --runner-receipt $rPath `
        --trust-store $trustStore --trust-pin $trustPin `
        --subject-digest $subject --file-count $fileCount `
        --expected-codex-exe $codexExe --expected-codex-sha256 $codexSha `
        --out $vOut 2>&1 | Out-String
    $ec = $LASTEXITCODE
    $doc = $null
    try { $doc = ($raw | ConvertFrom-Json) } catch {}
    if (-not $doc) {
        $doc = @{
            schema_version = 1; kind = "AES_REVIEW_GATE_ROLE_VERIFICATION";
            role = $role; run_id = $runId; ok = $false; status = "INVALID";
            exit_code = 4; errors = @("VERIFIER_OUTPUT_UNREADABLE");
            decision = $null; blockers = @(); raw_tail = $raw.Substring(0, [Math]::Min(1000, $raw.Length));
            claim_ceiling = "TEST_ENV_ONLY"; host_authenticity_verified = $false
        }
        $ec = 4
    }
    $doc | Add-Member -NotePropertyName verifier_exit_code -NotePropertyValue $ec -Force
    $doc | Add-Member -NotePropertyName verifier_sha256 -NotePropertyValue (Sha256 $verifyScript) -Force
    return $doc
}

$apiKey = [string]$env:OPENCODE_API_KEY
$gate = [ordered]@{
    schema_version = 2
    kind = "AES_R23_P0_8_REVIEW_GATE"
    run_id = $RunId
    started_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    gate_identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    api_key_source = "GATE_PROCESS_ENV_MEMORY_ONLY"
    api_key_written_to_disk = $false
    api_key_written_to_machine_env = $false
    ok = $false
    status = "INVALID"
    exit_code = 4
    roles = @()
}
$python = $null
try {
    if (-not $apiKey) { throw "API_KEY_ENV_MISSING_IN_GATE" }
    if ($RunId -notmatch '^[A-Za-z0-9._-]{8,80}$') { throw "RUN_ID_INVALID" }
    if (-not (Test-Path -LiteralPath $bootstrapCfg)) { throw "BOOTSTRAP_CONFIG_MISSING" }
    $cfg = Get-Content -LiteralPath $bootstrapCfg -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($cfg.schema_version -ne 2 -or $cfg.runtime_kind -ne "APPX_CODEX_EXE") {
        throw "BOOTSTRAP_CONFIG_RUNTIME_NOT_APPX"
    }
    $python = [string]$cfg.python_exe
    $codexExe = [string]$cfg.codex_exe
    $codexSha = [string]$cfg.codex_exe_sha256
    if (-not $python -or -not (Test-Path -LiteralPath $python)) { throw "PYTHON_EXE_MISSING" }
    if (-not $codexExe -or -not (Test-Path -LiteralPath $codexExe)) { throw "CODEX_EXE_MISSING" }
    if ($codexSha -notmatch '^[0-9a-f]{64}$') { throw "CODEX_EXE_SHA_INVALID" }
    if (-not (Test-Path -LiteralPath $verifyScript)) { throw "GATE_VERIFY_SCRIPT_MISSING" }
    if (-not $Workspace -and $cfg.workspace) { $Workspace = [string]$cfg.workspace }
    if (-not $Workspace -or -not (Test-Path -LiteralPath $Workspace)) { throw "WORKSPACE_MISSING" }
    if (-not $FreezeFile) {
        $FreezeFile = Join-Path $Workspace "AES\evidence\r23\AMBP\r23\R23-FREEZE.json"
    }
    if (-not (Test-Path -LiteralPath $FreezeFile)) { throw "FREEZE_RECEIPT_MISSING" }
    $freeze = Get-Content -LiteralPath $FreezeFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($freeze.kind -ne "AES_R23_FREEZE_RECEIPT" -or $freeze.frozen -ne $true -or
        $freeze.revision -ne "2026.12.27-r23-p0-rca-closure" -or
        $freeze.claim_ceiling -ne "TEST_ENV_ONLY") {
        throw "FREEZE_RECEIPT_INVALID"
    }
    $subject = [string]$freeze.subject_digest
    $fileCount = [int]$freeze.file_count
    if ($subject -notmatch '^[0-9a-f]{64}$' -or $fileCount -le 0) { throw "FREEZE_SUBJECT_INVALID" }
    $expectedRun = "r23-p0-" + $subject.Substring(0, 12)
    if ($RunId -ne $expectedRun) { throw "RUN_ID_SUBJECT_MISMATCH" }
    $gate.freeze_file = $FreezeFile
    $gate.freeze_sha256 = Sha256 $FreezeFile
    $gate.expected_subject_digest = $subject
    $gate.file_count = $fileCount
    $gate.trust_store_path = $trustStore
    $gate.trust_pin_path = $trustPin
    $gate.gate_verifier_sha256 = Sha256 $verifyScript
    $gate.codex_exe = $codexExe
    $gate.codex_exe_sha256 = $codexSha
    Log "GATE_BEGIN run_id=$RunId subject=$subject"
    foreach ($p in @($trustStore, $trustPin, (Join-Path $outBase "R1\public-key.json"),
                     (Join-Path $outBase "R2\public-key.json"))) {
        if (-not (Test-Path -LiteralPath $p)) { throw "PRECONDITION_MISSING:$p" }
    }

    foreach ($role in @("R1", "R2")) {
        $account = "AESReviewer$role"
        $reqDir = Join-Path $requestBase $role
        $outDir = Join-Path $outBase $role
        $reqPath = Join-Path $reqDir "request.json"
        $req = @{
            schema_version = 2
            kind = "AES_R23_REVIEW_REQUEST"
            run_id = $RunId
            role = $role
            account = $account
            workspace = $Workspace
            subject_digest = $subject
            file_count = $fileCount
            requested_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
            claim_ceiling = "TEST_ENV_ONLY"
        }
        [System.IO.File]::WriteAllText($reqPath, (($req | ConvertTo-Json -Depth 6) + "`n"),
            [System.Text.UTF8Encoding]::new($false))
        foreach ($f in @(Get-ChildItem -LiteralPath $outDir -File -ErrorAction SilentlyContinue)) {
            if ($f.Name -ieq "public-key.json") { continue }
            Remove-Item -LiteralPath $f.FullName -Force
        }
        Log "TRIGGER_BEGIN role=$role"
        $pipe = New-ReviewPipe $role $account $RunId
        $wait = $pipe.WaitForConnectionAsync()
        $taskName = "AES-Reviewer-$role-Review"
        & schtasks.exe /Run /TN $taskName | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "SCHTASKS_RUN_FAILED:${role}:$LASTEXITCODE" }
        if (-not $wait.Wait(180000)) { throw "REVIEWER_PIPE_CONNECT_TIMEOUT:$role" }
        $wait.GetAwaiter().GetResult()
        Log "PIPE_CONNECTED role=$role"
        $payload = @{ api_key = $apiKey; run_id = $RunId } | ConvertTo-Json -Compress
        $bytes = [Text.Encoding]::UTF8.GetBytes($payload)
        $len = [BitConverter]::GetBytes([int]$bytes.Length)
        $pipe.Write($len, 0, $len.Length)
        $pipe.Write($bytes, 0, $bytes.Length)
        $pipe.Flush()
        $pipe.Dispose()
        $bytes = $null
        $payload = $null
        Log "API_KEY_INJECTED role=$role"
        $runner = Wait-FileForRun (Join-Path $outDir "runner-receipt.json") $RunId $TimeoutSeconds
        $roleEntry = [ordered]@{
            role = $role
            account = $account
            runner_receipt = $runner
            decision = $null
            blockers = @()
            verdict_sha256 = $null
            runner_receipt_sha256 = $null
            verification = $null
            archive = $null
        }
        if (-not $runner) {
            $roleEntry.decision = $null
            $roleEntry.blockers = @("RUNNER_RECEIPT_MISSING_OR_TIMEOUT")
            $roleEntry.verification = @{
                ok = $false; status = "INVALID"; exit_code = 4;
                errors = @("RUNNER_RECEIPT_MISSING_OR_TIMEOUT");
                decision = $null; blockers = @(); raw_tail = ""
            }
            Log "ROLE_INVALID role=$role error=RUNNER_RECEIPT_MISSING_OR_TIMEOUT"
        } else {
            try {
                $archive = Copy-RoleArchive $role $RunId $outDir
                $roleEntry.archive = $archive
                $ver = Invoke-GateVerifier $role $RunId $archive.path $subject $fileCount $codexExe $codexSha
                $roleEntry.verification = $ver
                $roleEntry.decision = $ver.decision
                $roleEntry.blockers = @($ver.blockers)
                $roleEntry.verdict_sha256 = $ver.verdict_sha256
                $roleEntry.runner_receipt_sha256 = $ver.runner_receipt_sha256
                Log ("ROLE_VERIFIED role=$role status=$($ver.status) errors=" + (@($ver.errors) -join ","))
            } catch {
                $roleEntry.verification = @{
                    ok = $false; status = "INVALID"; exit_code = 4;
                    errors = @("ROLE_VERIFICATION_EXCEPTION:" + $_.Exception.Message);
                    decision = $null; blockers = @(); raw_tail = ""
                }
                $roleEntry.blockers = @("ROLE_VERIFICATION_EXCEPTION")
                Log "ROLE_EXCEPTION role=$role error=$($_.Exception.Message)"
            }
        }
        $gate.roles = @($gate.roles) + @($roleEntry)
    }
    $r1 = @($gate.roles | Where-Object { $_.role -eq "R1" })[0]
    $r2 = @($gate.roles | Where-Object { $_.role -eq "R2" })[0]
    $v1 = $r1.verification
    $v2 = $r2.verification
    $validStates = @("ACCEPT", "REJECT")
    if ($v1.status -eq "ACCEPT" -and $v2.status -eq "ACCEPT") {
        $gate.ok = $true
        $gate.status = "ACCEPTED"
        $gate.exit_code = 0
    } elseif (($v1.status -in $validStates) -and ($v2.status -in $validStates) -and
              ($v1.status -eq "REJECT" -or $v2.status -eq "REJECT")) {
        $gate.ok = $false
        $gate.status = "REVIEW_REJECTED"
        $gate.exit_code = 3
    } else {
        $gate.ok = $false
        $gate.status = "INVALID_OR_INCOMPLETE"
        $gate.exit_code = 4
    }
    $gate.finished_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    Write-GateReceipt $gate
    $runArchive = Join-Path $ArchiveRoot $RunId
    New-Item -ItemType Directory -Force -Path $runArchive | Out-Null
    $archGate = Join-Path $runArchive "gate-receipt.json"
    Copy-Item -LiteralPath $receiptPath -Destination $archGate -Force
    $manifestRows = @()
    foreach ($f in @(Get-ChildItem -LiteralPath $runArchive -Recurse -File -ErrorAction SilentlyContinue |
                     Where-Object { $_.Name -ne "manifest.json" })) {
        $manifestRows += @{
            path = $f.FullName.Substring($runArchive.Length).TrimStart('\').Replace('\', '/')
            sha256 = (Sha256 $f.FullName)
            bytes = $f.Length
        }
    }
    $manifest = @{
        schema_version = 1
        kind = "AES_REVIEW_ARCHIVE_MANIFEST"
        run_id = $RunId
        subject_digest = $subject
        file_count = $fileCount
        gate_status = [string]$gate.status
        gate_exit_code = [int]$gate.exit_code
        gate_receipt_sha256 = (Sha256 $archGate)
        files = $manifestRows
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
        created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    }
    $manifestPath = Join-Path $runArchive "manifest.json"
    [System.IO.File]::WriteAllText(
        $manifestPath, (($manifest | ConvertTo-Json -Depth 12) + "`n"),
        [System.Text.UTF8Encoding]::new($false))
    Log ("GATE_DONE status=$($gate.status) exit=$($gate.exit_code) r1=$($r1.decision) r2=$($r2.decision)")
    $apiKey = $null
    Remove-Item Env:\OPENCODE_API_KEY -ErrorAction SilentlyContinue
    exit [int]$gate.exit_code
} catch {
    $gate.finished_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    $gate.ok = $false
    $gate.status = "INVALID_OR_INCOMPLETE"
    $gate.exit_code = 4
    $gate.error = $_.Exception.Message
    try { Write-GateReceipt $gate } catch {}
    Log ("GATE_ERROR " + $_.Exception.Message)
    $apiKey = $null
    Remove-Item Env:\OPENCODE_API_KEY -ErrorAction SilentlyContinue
    exit 4
}
