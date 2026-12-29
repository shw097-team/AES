param(
  [string]$TaskName = "AES-Card21-T11T12-Watch-20261229",
  [int]$LeadSeconds = 90
)
$ErrorActionPreference = "Stop"
$card = Split-Path -Parent $PSScriptRoot
$ws = Split-Path -Parent $card
$python = "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe"
$tick = Join-Path $card "scripts\standing_watch_tick.py"
$now = Get-Date
$at = $now.AddSeconds($LeadSeconds)
$iso = $at.ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
$arg = "-B `"$tick`" --scheduled-for $iso --task-id $TaskName --mechanism WINDOWS_TASK_SCHEDULER_ONE_SHOT"
$action = New-ScheduledTaskAction -Execute $python -Argument $arg -WorkingDirectory $card
$trigger = New-ScheduledTaskTrigger -Once -At $at
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 5) -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
$task = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName
$xmlPath = Join-Path $card "watcher\TASK-XML.xml"
Export-ScheduledTask -TaskName $TaskName | Set-Content -LiteralPath $xmlPath -Encoding UTF8
$xmlSha = (Get-FileHash -LiteralPath $xmlPath -Algorithm SHA256).Hash.ToLowerInvariant()
$queryPath = Join-Path $card "watcher\schtasks-query.txt"
& schtasks.exe /Query /TN $TaskName /V /FO LIST | Set-Content -LiteralPath $queryPath -Encoding UTF8
$out = @{
  schema_version = 1
  kind = "CARD21_WATCHER_TASK_SETUP"
  task_name = $TaskName
  mechanism = "WINDOWS_TASK_SCHEDULER_ONE_SHOT"
  scheduled_for_utc = $iso
  created_at_local = $now.ToString("o")
  principal = "$env:USERDOMAIN\$env:USERNAME"
  enabled = ([string]$task.State -notin @("Disabled"))
  state = [string]$task.State
  next_run_local = if ($info.NextRunTime) { $info.NextRunTime.ToString("o") } else { $null }
  last_run_local = if ($info.LastRunTime) { $info.LastRunTime.ToString("o") } else { $null }
  last_task_result = $info.LastTaskResult
  task_xml_path = "CARD21-B-LEDGER-2026-12-29/watcher/TASK-XML.xml"
  task_xml_sha256 = $xmlSha
  query_path = "CARD21-B-LEDGER-2026-12-29/watcher/schtasks-query.txt"
  action_execute = $action.Execute
  action_arguments = $action.Arguments
  verified_no_manual_run = $true
}
$out | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $card "watcher\TASK-SETUP.json") -Encoding UTF8
Write-Output ($out | ConvertTo-Json -Depth 8)
