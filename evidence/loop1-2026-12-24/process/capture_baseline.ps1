param(
  [string]$Workspace = "C:\Projects\Agent_Workspace\AES_Workspace",
  [string]$OutDir = "research\aes-fullstack-1.0.0-operational-loop-2026-12-24\evidence\baseline"
)

$ErrorActionPreference = "Continue"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = Join-Path $Workspace "AES\src"
$out = Join-Path $Workspace $OutDir
New-Item -ItemType Directory -Force -Path $out | Out-Null

function Capture([string]$Name, [string]$Cmd) {
  $raw = & powershell -NoProfile -Command $Cmd 2>&1 | Out-String
  $code = $LASTEXITCODE
  $raw | Set-Content -LiteralPath (Join-Path $out ($Name + ".txt")) -Encoding UTF8
  [ordered]@{ name = $Name; command = $Cmd; exit = $code; output_file = ($Name + ".txt"); bytes = (Get-Item -LiteralPath (Join-Path $out ($Name + ".txt"))).Length } |
    ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $out ($Name + ".meta.json")) -Encoding UTF8
}

Capture "workspace-listing" "Get-ChildItem -Force '$Workspace' | Select-Object Mode,Length,LastWriteTime,Name | ConvertTo-Json -Depth 3"
Capture "aes-head-status" "git -C '$Workspace\AES' status --short --branch; git -C '$Workspace\AES' log -1 --format='%H %cI %s'; git -C '$Workspace\AES' rev-parse HEAD^{tree}; git -C '$Workspace\AES' remote -v"
Capture "ckrs-head-status" "git -C '$Workspace\AES-CKRS' status --short --branch; git -C '$Workspace\AES-CKRS' log -1 --format='%H %cI %s'; git -C '$Workspace\AES-CKRS' rev-parse HEAD^{tree}; git -C '$Workspace\AES-CKRS' tag --points-at HEAD"
Capture "pa-head-status" "git -C '$Workspace\AES-PA-ASES' status --short --branch; git -C '$Workspace\AES-PA-ASES' log -1 --format='%H %cI %s'; git -C '$Workspace\AES-PA-ASES' rev-parse HEAD^{tree}; git -C '$Workspace\AES-PA-ASES' tag --points-at HEAD"
Capture "aes-version" "Set-Location '$Workspace\AES'; python -B -m aes version"
Capture "aes-doctor" "Set-Location '$Workspace\AES'; python -B -m aes doctor --ckrs-root '$Workspace\AES-CKRS\plugin-dist\ckrs'"
Capture "aes-loop-status" "Set-Location '$Workspace\AES'; python -B -m aes loop status"
Capture "aes-verify-manifest" "Set-Location '$Workspace\AES'; python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir ."
Capture "aes-tag-target" "git -C '$Workspace\AES' rev-parse v1.0.0^{}; git -C '$Workspace\AES' show -s --format='%H %cI %s' v1.0.0^{}"
Capture "plugin-versions" "python -B '$Workspace\AES-CKRS\plugin-dist\ckrs\scripts\ckrs.py' version; python -B -m pa_ases --version"
Capture "artifact-hashes" "Get-FileHash -Algorithm SHA256 '$Workspace\AES\release\aes-1.0.0-plugin.zip','$Workspace\AES-CKRS\releases\ckrs-0.7.0-skills-plugin.zip','$Workspace\AES\gpt-upgrade-2026-12-23-v100\pa-ases-blueprint-compiler-0.5.0.zip','$Workspace\AES\gpt-upgrade-2026-12-23-v100\pa-ases-fde-stack-0.4.0.zip','$Workspace\AES\evidence\v1\delivery\remote-readback.json' | Select-Object Path,Hash | ConvertTo-Json -Depth 3"

