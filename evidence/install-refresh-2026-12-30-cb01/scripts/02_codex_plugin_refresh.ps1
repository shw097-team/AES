# Ticket 60: official Codex plugin remove+add for the four AES marketplace components.
# Must be run with access to C:\Users\user\.codex (escalated). Never edits cache files directly.
$ErrorActionPreference = 'Continue'
$room = 'C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01'
$rc = Join-Path $room 'codex-plugin-cli-receipts'
$raw = Join-Path $room 'raw'
New-Item -ItemType Directory -Force -Path $rc, $raw | Out-Null
$names = @('aes', 'ckrs', 'pa-ases-blueprint-compiler', 'pa-ases-fde-stack')
$seq = 0
$summary = @()
foreach ($n in $names) {
  foreach ($op in @('remove', 'add')) {
    $seq++
    $tag = '{0:D2}-{1}-{2}' -f $seq, $op, $n
    $pluginId = "$n@aes-fullstack-v112-20261226"
    $outFile = Join-Path $rc ($tag + '.stdout.json')
    $errFile = Join-Path $rc ($tag + '.stderr.txt')
    $exitFile = Join-Path $rc ($tag + '.exit.txt')
    if ($op -eq 'remove') {
      & codex plugin remove $pluginId --json 1> $outFile 2> $errFile
    } else {
      & codex plugin add $pluginId --json 1> $outFile 2> $errFile
    }
    $ec = $LASTEXITCODE
    Set-Content -LiteralPath $exitFile -Value $ec -Encoding ascii
    $summary += [pscustomobject]@{ step = $tag; plugin = $n; op = $op; exit = $ec }
  }
}
$seq++
$listOut = Join-Path $room 'plugin-list-after.json'
$listErr = Join-Path $rc '09-plugin-list-after.stderr.txt'
& codex plugin list --json --marketplace aes-fullstack-v112-20261226 1> $listOut 2> $listErr
$listEc = $LASTEXITCODE
Set-Content -LiteralPath (Join-Path $rc '09-plugin-list-after.exit.txt') -Value $listEc -Encoding ascii
Copy-Item -LiteralPath $listOut -Destination (Join-Path $rc '09-plugin-list-after.stdout.json') -Force
Copy-Item -LiteralPath 'C:\Users\user\.codex\config.toml' -Destination (Join-Path $raw 'config.after.toml') -Force
$summary | Format-Table -AutoSize | Out-String -Width 200 | Write-Output
Write-Output "plugin_list_after_exit=$listEc"
