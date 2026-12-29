param(
    [Parameter(Mandatory=$true)][ValidateSet('ACCEPT','REJECT')][string]$Verdict,
    [switch]$AllChecksOk,
    [string]$Principal = 'seat2-claude-code-deepseek-v4.1-flash',
    [string]$Note = ''
)
# Sign the second-seat verifier's own verdict and write the receipt directly
# under AES/AMBP/r23/review/ (bound to the current manifest/denominator/subject).
$ErrorActionPreference = 'Stop'
$ws = 'C:\Projects\Agent_Workspace\AES_Workspace'
$py = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$signer = Join-Path $ws 'construction\AES-P1-UPGRADE-2026-12-28-01\scripts\spec_verifier_sign.py'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$argsList = @('-B', $signer, '--verdict', $Verdict, '--principal', $Principal, '--note', $Note)
if ($AllChecksOk) { $argsList += '--all-checks-ok' }
& $py @argsList
