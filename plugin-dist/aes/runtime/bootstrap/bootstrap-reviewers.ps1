#Requires -Version 5.1
# Single elevated entry point for AES r23 reviewer-gate bootstrap.
# Idempotent: existing accounts/keys/tasks are verified, never regenerated.
# Passwords are generated/held in elevated process memory only; never logged,
# written to disk, or included in the result receipt.
param(
    [string]$Workspace,
    [string]$ProgramRoot = (Join-Path $env:ProgramData "AES"),
    [string]$PythonExe,
    [string]$CodexExe,
    [string]$CodexExeSha256,
    [string]$ResultPath,
    [switch]$Remove,
    [switch]$ExecuteRemoval,
    [switch]$DryRun,
    [switch]$ElevatedChild
)
$ErrorActionPreference = "Stop"
$scriptDir = $PSScriptRoot
. (Join-Path $scriptDir "common.ps1")

function Resolve-BootstrapConfig {
    if (-not $Workspace) {
        $probe = $scriptDir
        $cand = $null
        while ($probe) {
            if ((Test-Path -LiteralPath (Join-Path $probe "AES")) -and (Test-Path -LiteralPath (Join-Path $probe "AES-PA-ASES"))) {
                $cand = $probe; break
            }
            $parent = Split-Path -Parent $probe
            if (-not $parent -or $parent -eq $probe) { break }
            $probe = $parent
        }
        if ($cand) { $script:Workspace = $cand } else { $script:Workspace = (Get-Location).Path }
    }
    if (-not $PythonExe) { $script:PythonExe = $env:AES_PYTHON }
    if (-not $PythonExe -or -not (Test-Path -LiteralPath $PythonExe)) {
        $found = $null
        $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($cmd -and (Test-Path -LiteralPath $cmd.Source)) { $found = $cmd.Source }
        if (-not $found) {
            $py = Get-Command py.exe -ErrorAction SilentlyContinue
            if ($py) {
                try {
                    $out = & $py.Source -3 -c "import sys;print(sys.executable)" 2>$null
                    if ($out -and (Test-Path -LiteralPath ([string]$out).Trim())) {
                        $found = ([string]$out).Trim()
                    }
                } catch {}
            }
        }
        if ($found) { $script:PythonExe = $found }
    }
    if (-not $CodexExe) {
        if ($env:AES_CODEX_EXE -and (Test-Path -LiteralPath $env:AES_CODEX_EXE)) {
            $script:CodexExe = $env:AES_CODEX_EXE
        } else {
            $pkgRoot = Join-Path $env:ProgramFiles ("Win" + "dowsApps")
            $pinned = Join-Path $pkgRoot "OpenAI.Codex_26.1218.6710.0_x64__2p2nqsd0c76g0\app\resources\codex.exe"
            if (Test-Path -LiteralPath $pinned) { $script:CodexExe = $pinned }
        }
    }
    if (-not $CodexExeSha256 -and $CodexExe -and (Test-Path -LiteralPath $CodexExe)) {
        $script:CodexExeSha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $CodexExe).Hash.ToLowerInvariant()
    }
    if (-not $ResultPath) {
        $leaf = if ($Remove) { "remove-result.json" } else { "bootstrap-result.json" }
        $script:ResultPath = Join-Path $ProgramRoot ("audit\" + $leaf)
    }
}

Resolve-BootstrapConfig

function Append-ElevationLog([bool]$ok, [string]$errText) {
    if (-not (Test-Elevated)) { return }
    try {
        $audit = Join-Path $ProgramRoot "audit"
        New-Item -ItemType Directory -Force -Path $audit | Out-Null
        $fp = $null
        if (-not $ok -and $errText) {
            $sha = [System.Security.Cryptography.SHA256]::Create().ComputeHash(
                [Text.Encoding]::UTF8.GetBytes($errText))
            $fp = ([BitConverter]::ToString($sha)).Replace("-", "").ToLowerInvariant().Substring(0, 16)
        }
        $kind = if ($Remove) { "remove" } else { "bootstrap" }
        $entry = @{
            at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
            kind = $kind
            ok = $ok
            elevated = $true
            identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
            error_fingerprint = $fp
        } | ConvertTo-Json -Compress
        Add-Content -LiteralPath (Join-Path $audit "elevation-log.jsonl") -Value $entry -Encoding UTF8
    } catch {}
}

function Write-BootstrapError([string]$code, [hashtable]$stageResults) {
    Append-ElevationLog $false $code
    $doc = @{
        schema_version = 1
        kind = if ($Remove) { "AES_REVIEWER_GATE_REMOVE_RESULT" } else { "AES_REVIEWER_BOOTSTRAP_RESULT" }
        ok = $false
        error = $code
        created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        elevated = (Test-Elevated)
        uac_elevations_this_invocation = if (Test-Elevated) { 1 } else { 0 }
        stage_results = $stageResults
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
    }
    try {
        $dir = Split-Path -Parent $ResultPath
        if ($dir) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
        Write-Utf8Json -Path $ResultPath -Obj $doc -Depth 8
    } catch {}
    Write-Output ($doc | ConvertTo-Json -Depth 6)
}

if ($DryRun) {
    $doc = @{
        schema_version = 1
        kind = "AES_REVIEWER_BOOTSTRAP_DRYRUN"
        ok = $true
        created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        workspace = $Workspace
        program_root = $ProgramRoot
        python_exe = $PythonExe
        runtime_kind = "APPX_CODEX_EXE"
        codex_exe = $CodexExe
        codex_exe_sha256 = $CodexExeSha256
        credential_mode = "Password"
        password_plaintext_written_to_disk = $false
        elevated = (Test-Elevated)
        note = "parameter resolution only; no OS changes performed"
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
    }
    if ($ResultPath -and $ResultPath -ne (Join-Path $ProgramRoot "audit\bootstrap-result.json")) {
        try { Write-Utf8Json -Path $ResultPath -Obj $doc -Depth 6 } catch {}
    }
    Write-Output ($doc | ConvertTo-Json -Depth 6)
    exit 0
}

if (-not $ElevatedChild) {
    $pre = @()
    if (-not (Test-Path -LiteralPath $Workspace)) { $pre += "WORKSPACE_NOT_FOUND" }
    if (-not $PythonExe -or -not (Test-Path -LiteralPath $PythonExe)) { $pre += "PYTHON_NOT_FOUND" }
    if (-not $CodexExe -or -not (Test-Path -LiteralPath $CodexExe)) { $pre += "CODEX_EXE_NOT_FOUND" }
    if (-not $CodexExeSha256 -or $CodexExeSha256 -notmatch '^[0-9a-f]{64}$') { $pre += "CODEX_EXE_SHA_INVALID" }
    foreach ($f in @("common.ps1", "01_accounts_acls.ps1", "02_scheduler_keys_trust.ps1",
                     "03_readiness_and_isolation.ps1", "04_remove_reviewers.ps1",
                     "keygen_reviewer.ps1", "sign_payload.ps1", "reviewer_task.ps1",
                     "run_review_gate.ps1", "review_runner.py", "gate_verify.py",
                     "run_custody_worker.py", "build_trust_store.py",
                     "readiness_tool.py")) {
        if (-not (Test-Path -LiteralPath (Join-Path $scriptDir $f))) { $pre += "ASSET_MISSING:$f" }
    }
    foreach ($f in @("common.ps1", "01_accounts_acls.ps1", "02_scheduler_keys_trust.ps1",
                     "03_readiness_and_isolation.ps1", "04_remove_reviewers.ps1",
                     "keygen_reviewer.ps1", "sign_payload.ps1", "reviewer_task.ps1",
                     "run_review_gate.ps1")) {
        $t = $null; $e = $null
        [void][System.Management.Automation.Language.Parser]::ParseFile((Join-Path $scriptDir $f), [ref]$t, [ref]$e)
        if ($e -and $e.Count -gt 0) { $pre += "PS_SYNTAX:$f" }
    }
    if ($pre.Count -gt 0) {
        Write-BootstrapError ("PREFLIGHT_FAILED:" + ($pre -join ",")) @{ preflight = "failed" }
        exit 6
    }
}

if (-not (Test-Elevated) -and -not $ElevatedChild) {
    $argList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`"",
                 "-Workspace", "`"$Workspace`"", "-ProgramRoot", "`"$ProgramRoot`"",
                 "-ResultPath", "`"$ResultPath`"", "-ElevatedChild")
    if ($PythonExe) { $argList += @("-PythonExe", "`"$PythonExe`"") }
    if ($CodexExe) { $argList += @("-CodexExe", "`"$CodexExe`"") }
    if ($CodexExeSha256) { $argList += @("-CodexExeSha256", "`"$CodexExeSha256`"") }
    if ($Remove) { $argList += "-Remove" }
    if ($ExecuteRemoval) { $argList += "-ExecuteRemoval" }
    try {
        $p = Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList $argList -PassThru -Wait
        exit $p.ExitCode
    } catch {
        $stage = @{ elevation = "FAILED:" + $_.Exception.Message }
        Write-BootstrapError ("ELEVATION_REQUIRED:" + $_.Exception.Message) $stage
        exit 5
    }
}

if (-not (Test-Elevated)) {
    Write-BootstrapError "NOT_ELEVATED" @{}
    exit 5
}

$stageResults = @{}
try {
    if (-not (Test-Path -LiteralPath $PythonExe)) { throw "PYTHON_NOT_FOUND:$PythonExe" }
    if (-not $CodexExe -or -not (Test-Path -LiteralPath $CodexExe)) { throw "CODEX_EXE_NOT_FOUND:$CodexExe" }
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $CodexExe).Hash.ToLowerInvariant() -ne $CodexExeSha256) {
        throw "CODEX_EXE_SHA_MISMATCH"
    }
    if (-not (Test-Path -LiteralPath $Workspace)) { throw "WORKSPACE_NOT_FOUND:$Workspace" }
    $aesSrc = (Resolve-Path (Join-Path $scriptDir "..\src")).Path
    $Ctx = @{
        Passwords = @{}
        StageResults = $stageResults
        AesSrc = $aesSrc
    }
    $mainAccounts = @($env:USERNAME)
    if (Get-LocalUser -Name "CodexSandboxOffline" -ErrorAction SilentlyContinue) {
        $mainAccounts += "CodexSandboxOffline"
    }
    $hash = @{
        domain = (Get-Domain)
        program_root = [IO.Path]::GetFullPath($ProgramRoot)
        workspace = [IO.Path]::GetFullPath($Workspace)
        python_exe = $PythonExe
        runtime_kind = "APPX_CODEX_EXE"
        codex_exe = $CodexExe
        codex_exe_sha256 = $CodexExeSha256
        main_accounts = @($mainAccounts | Select-Object -Unique)
    }
    $resultDir = Split-Path -Parent $ResultPath
    if ($resultDir) { New-Item -ItemType Directory -Force -Path $resultDir | Out-Null }

    if ($Remove) {
        . (Join-Path $scriptDir "04_remove_reviewers.ps1") -Cfg $hash -Ctx $Ctx -Execute:$ExecuteRemoval
        $doc = @{
            schema_version = 1
            kind = "AES_REVIEWER_GATE_REMOVE_RESULT"
            ok = $true
            created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
            elevated = $true
            identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
            executed = [bool]$ExecuteRemoval
            plan = $Ctx.RemovePlan
            result = $Ctx.RemoveResult
            claim_ceiling = "TEST_ENV_ONLY"
            host_authenticity_verified = $false
        }
        Write-Utf8Json -Path $ResultPath -Obj $doc -Depth 12
        Write-Output ($doc | ConvertTo-Json -Depth 3)
        exit 0
    }

    . (Join-Path $scriptDir "01_accounts_acls.ps1") -Cfg $hash -Ctx $Ctx
    . (Join-Path $scriptDir "02_scheduler_keys_trust.ps1") -Cfg $hash -Ctx $Ctx
    . (Join-Path $scriptDir "03_readiness_and_isolation.ps1") -Cfg $hash -Ctx $Ctx

    $doc = @{
        schema_version = 1
        kind = "AES_REVIEWER_BOOTSTRAP_RESULT"
        ok = $true
        created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        elevated = $true
        identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
        credential_mode = "Password"
        uac_elevations_this_invocation = 1
        elevation_log = "audit/elevation-log.jsonl"
        password_plaintext_written_to_disk = $false
        passwords_in_result = $false
        workspace = $hash.workspace
        program_root = $hash.program_root
        python_exe = $PythonExe
        runtime_kind = "APPX_CODEX_EXE"
        codex_exe = $CodexExe
        codex_exe_sha256 = $CodexExeSha256
        stage_results = $stageResults
        accounts = $Ctx.Accounts
        reviewer_group = $Ctx.ReviewerGroup
        reviewer_group_existed_before = $Ctx.GroupExistedBefore
        workspace_deny_applied = $Ctx.WorkspaceDenyApplied
        npm_acl_state = $Ctx.NpmAclState
        tasks = $Ctx.Tasks
        keygen = $Ctx.Keygen
        trust_store_reused = $Ctx.TrustStoreReused
        trust_store_operation = $Ctx.TrustStoreOperation
        readiness_receipt_path = $Ctx.ReadinessReceiptPath
        readiness_receipt_digest = $Ctx.ReadinessReceiptDigest
        acls = @{
            program_root = $Ctx.ProgramRootAcl
            trust = $Ctx.TrustAcl
            gate = $Ctx.GateAcl
            audit = $Ctx.AuditAcl
        }
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
    }
    Write-Utf8Json -Path $ResultPath -Obj $doc -Depth 14
    Append-ElevationLog $true ""
    Write-Output ($doc | ConvertTo-Json -Depth 3)
    exit 0
} catch {
    $where = ""
    try {
        $where = "$($_.InvocationInfo.ScriptName):$($_.InvocationInfo.ScriptLineNumber): $($_.InvocationInfo.Line)"
    } catch {}
    Write-BootstrapError ($_.Exception.Message + " @ " + $where) $stageResults
    exit 1
}
