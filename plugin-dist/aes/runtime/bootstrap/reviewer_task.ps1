#Requires -Version 5.1
param(
    [Parameter(Mandatory=$true)][ValidateSet("R1","R2")][string]$Role,
    [string]$ProgramRoot
)
$ErrorActionPreference = "Stop"
if (-not $ProgramRoot) { $ProgramRoot = Join-Path $env:ProgramData "AES" }
$gateDir = Join-Path $ProgramRoot "gate"
$reqPath = Join-Path $ProgramRoot "review-requests\$Role\request.json"
$outDir = Join-Path $ProgramRoot "review-output\$Role"
$cfgPath = Join-Path $ProgramRoot "trust\reviewers\bootstrap-config.json"
$cfg = Get-Content -LiteralPath $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
$configInvalid = ($cfg.schema_version -ne 2 -or $cfg.runtime_kind -ne "APPX_CODEX_EXE")
$workspace = [string]$cfg.workspace
$python = [string]$cfg.python_exe
$codexExe = [string]$cfg.codex_exe
$codexSha = [string]$cfg.codex_exe_sha256
if ($Role -eq "R1") {
    $account = "AESReviewerR1"
    $keyName = "AESReviewerR1-r23-20261227"
} else {
    $account = "AESReviewerR2"
    $keyName = "AESReviewerR2-r23-20261227"
}

function Save-Error([string]$code) {
    $obj = @{ ok = $false; error = $code; role = $Role; account = $account;
              at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ") }
    try {
        [System.IO.File]::WriteAllText((Join-Path $outDir "task-error.json"),
            ($obj | ConvertTo-Json -Depth 4), [System.Text.UTF8Encoding]::new($false))
    } catch {}
}

$key = $null
try {
    if ($configInvalid) { Save-Error "BOOTSTRAP_CONFIG_RUNTIME_NOT_APPX"; exit 4 }
    if ($env:USERNAME -ine $account) { Save-Error "WRONG_ACCOUNT:$($env:USERNAME)"; exit 4 }
    if (-not (Test-Path -LiteralPath $reqPath)) { Save-Error "REQUEST_MISSING"; exit 4 }
    $req = Get-Content -LiteralPath $reqPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($req.role -ne $Role -or $req.account -ne $account) { Save-Error "REQUEST_IDENTITY_MISMATCH"; exit 4 }
    if ($req.PSObject.Properties.Name -contains "workspace" -and [string]$req.workspace) {
        $workspace = [string]$req.workspace
    }
    $runId = [string]$req.run_id
    if ($runId -notmatch '^[A-Za-z0-9._-]{8,80}$') { Save-Error "RUN_ID_INVALID"; exit 4 }
    $pipeName = "AESReviewGate-$runId-$Role"

    $client = New-Object System.IO.Pipes.NamedPipeClientStream(
        ".", $pipeName, [System.IO.Pipes.PipeDirection]::In, [System.IO.Pipes.PipeOptions]::None)
    try {
        $client.Connect(120000)
        $lenBuf = New-Object byte[] 4
        $got = 0
        while ($got -lt 4) {
            $n = $client.Read($lenBuf, $got, 4 - $got)
            if ($n -le 0) { throw "PIPE_EOF_LENGTH" }
            $got += $n
        }
        $length = [BitConverter]::ToInt32($lenBuf, 0)
        if ($length -le 0 -or $length -gt 8192) { throw "PIPE_LENGTH_INVALID" }
        $buf = New-Object byte[] $length
        $got = 0
        while ($got -lt $length) {
            $n = $client.Read($buf, $got, $length - $got)
            if ($n -le 0) { throw "PIPE_EOF_DATA" }
            $got += $n
        }
    } finally {
        $client.Dispose()
    }
    $payload = [Text.Encoding]::UTF8.GetString($buf) | ConvertFrom-Json
    $key = [string]$payload.api_key
    $buf = $null
    if (-not $key) { Save-Error "EMPTY_API_KEY"; exit 4 }
    $env:OPENCODE_API_KEY = $key
    $env:CODEX_HOME = Join-Path $ProgramRoot "reviewers\$Role\codex-home"
    & $python -B (Join-Path $gateDir "review_runner.py") `
        --role $Role --account $account --workspace $workspace `
        --output-dir $outDir --request-file $reqPath `
        --signer (Join-Path $gateDir "sign_payload.ps1") --key-name $keyName `
        --program-root $ProgramRoot --codex-exe $codexExe `
        --codex-exe-sha256 $codexSha
    $ec = $LASTEXITCODE
    exit $ec
} catch {
    Save-Error ("EXCEPTION:" + $_.Exception.Message)
    exit 3
} finally {
    Remove-Item Env:\OPENCODE_API_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:\CODEX_HOME -ErrorAction SilentlyContinue
    $key = $null
}
