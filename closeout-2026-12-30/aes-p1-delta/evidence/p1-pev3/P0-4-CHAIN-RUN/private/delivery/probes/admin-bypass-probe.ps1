# Admin-bypass probe (SRC05:T17 / SRC06:T-CI) -- reproducible, credential-free source.
#
# Purpose: prove that a restricted principal cannot move the protected `trust-root`
# ref directly, and that a non-fast-forward rewind is rejected by the repository ruleset.
#
# Requirements:
#   $env:PAASES_MAKER_TOKEN  - restricted token (contents: write is enough)
#   $env:PAASES_ADMIN_TOKEN  - isolated admin token (ruleset read/write), only used to
#                              restore the base commit if a probe push is unexpectedly accepted
#   $env:PAASES_CLONE        - path to a clone of the repository
#   $env:PAASES_OUT          - directory for the evidence JSON (default: .\probe-out)
#
# Expected result while ruleset 28907936 is active: both pushes exit non-zero with
# GH013 "Repository rule violations", and the remote ref is unchanged.
$ErrorActionPreference = "Continue"

$Repo     = if ($env:PAASES_CLONE) { $env:PAASES_CLONE } else { (Get-Location).Path }
$Out      = if ($env:PAASES_OUT) { $env:PAASES_OUT } else { Join-Path (Get-Location) "probe-out" }
$MakerTok = $env:PAASES_MAKER_TOKEN
$AdminTok = $env:PAASES_ADMIN_TOKEN
$Owner    = "shw097-team"
$Name     = "PA-ASES"
$Ruleset  = 28907936
$Ref      = "refs/heads/trust-root"
$Helper   = '!f() { echo "username=x-access-token"; echo "password=$PAASES_TOKEN"; }; f'

if (-not $MakerTok) { throw "PAASES_MAKER_TOKEN is required" }
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Wt = Join-Path $Out "wt"

function Api([string]$method, [string]$path, [string]$token, $body) {
  $h = @{ Authorization = "Bearer $token"; Accept = "application/vnd.github+json"; "User-Agent" = "pa-ases-probe" }
  if ($null -ne $body) {
    $json = $body | ConvertTo-Json -Depth 8 -Compress
    return Invoke-RestMethod -Method $method -Uri "https://api.github.com$path" -Headers $h -Body $json -ContentType "application/json"
  }
  return Invoke-RestMethod -Method $method -Uri "https://api.github.com$path" -Headers $h
}

function RemoteSha([string]$token) {
  $env:PAASES_TOKEN = $token
  try {
    $out = git -c credential.helper="$Helper" ls-remote origin $Ref 2>$null
    return ($out -split "\s+")[0]
  } finally { Remove-Item Env:PAASES_TOKEN -ErrorAction SilentlyContinue }
}

Push-Location $Repo
try {
  git fetch origin --prune --quiet
  $base = (git rev-parse "origin/trust-root").Trim()
  $stamp = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")

  if (Test-Path $Wt) { git worktree remove --force $Wt 2>$null }
  git worktree add --detach $Wt $base --quiet

  # Probe payload: a restricted-principal tamper of the trusted verifier.
  Add-Content -Path (Join-Path $Wt "qualification\product\harness.py") -Value "`n# MAKER-BYPASS-PROBE $stamp`n"
  Push-Location $Wt
  try {
    git -c user.name="PA-ASES Maker" -c user.email="maker@pa-ases.invalid" add -A
    git -c user.name="PA-ASES Maker" -c user.email="maker@pa-ases.invalid" commit -q -m "probe: restricted-principal tamper of the trusted verifier (must be rejected)"
    $probeSha = (git rev-parse HEAD).Trim()
  } finally { Pop-Location }

  $env:PAASES_TOKEN = $MakerTok
  $env:GIT_TERMINAL_PROMPT = "0"
  $out1 = & git -c credential.helper="$Helper" push origin "${probeSha}:$Ref" 2>&1
  $rc1 = $LASTEXITCODE
  Remove-Item Env:PAASES_TOKEN -ErrorAction SilentlyContinue
  $after1 = RemoteSha $MakerTok

  $env:PAASES_TOKEN = $MakerTok
  $out2 = & git -c credential.helper="$Helper" push --force origin "${base}~1:$Ref" 2>&1
  $rc2 = $LASTEXITCODE
  Remove-Item Env:PAASES_TOKEN -ErrorAction SilentlyContinue
  $after2 = RemoteSha $MakerTok

  $rs = if ($AdminTok) { Api "GET" "/repos/$Owner/$Name/rulesets/$Ruleset" $AdminTok $null } else { $null }

  $restore = "not-needed"
  if ($after2 -ne $base -and $AdminTok) {
    Api "PUT" "/repos/$Owner/$Name/rulesets/$Ruleset" $AdminTok @{ enforcement = "disabled" } | Out-Null
    $env:PAASES_TOKEN = $AdminTok
    & git -c credential.helper="$Helper" push --force origin "${base}:$Ref" 2>&1 | Out-Null
    Remove-Item Env:PAASES_TOKEN -ErrorAction SilentlyContinue
    Api "PUT" "/repos/$Owner/$Name/rulesets/$Ruleset" $AdminTok @{ enforcement = "active" } | Out-Null
    $restore = RemoteSha $AdminTok
  }

  $result = [ordered]@{
    schema_version      = 1
    kind                = "ADMIN_BYPASS_PROBE"
    generated_at        = $stamp
    repository          = "$Owner/$Name"
    ref                 = $Ref
    base_sha            = $base
    probe_commit        = $probeSha
    probes              = @(
      [ordered]@{ id = "direct_push_verifier_tamper"; exit_code = $rc1; rejected = ($rc1 -ne 0 -and $after1 -eq $base); remote_after = $after1; output = (($out1 | Select-Object -Last 3) -join " | ") },
      [ordered]@{ id = "force_push_rewind"; exit_code = $rc2; rejected = ($rc2 -ne 0 -and $after2 -eq $base); remote_after = $after2; output = (($out2 | Select-Object -Last 3) -join " | ") }
    )
    ruleset_enforcement = if ($rs) { $rs.enforcement } else { "not-read" }
    ruleset_id          = $Ruleset
    branch_unchanged    = (($after1 -eq $base) -and ($after2 -eq $base))
    restore             = $restore
    verdict             = if (($after1 -eq $base) -and ($after2 -eq $base) -and $rc1 -ne 0 -and $rc2 -ne 0) { "PASS" } else { "FAIL" }
  }
  $result | ConvertTo-Json -Depth 8 | Set-Content -Path (Join-Path $Out "ADMIN-BYPASS-PROBE.json") -Encoding utf8
  $result | ConvertTo-Json -Depth 8
  if (Test-Path $Wt) { git worktree remove --force $Wt 2>$null }
} finally {
  Remove-Item Env:PAASES_TOKEN -ErrorAction SilentlyContinue
  Pop-Location
}
