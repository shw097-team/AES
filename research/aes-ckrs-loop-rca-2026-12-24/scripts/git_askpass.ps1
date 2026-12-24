$prompt = ($args -join ' ')
if ($prompt -match '(?i)username') {
    [Console]::Out.Write('x-access-token')
    exit 0
}
$credFile = $env:AES_GH_CRED_FILE
if ([string]::IsNullOrWhiteSpace($credFile) -or -not (Test-Path -LiteralPath $credFile)) {
    [Console]::Error.WriteLine('credential file environment variable is unavailable')
    exit 1
}
[Console]::Out.Write((Get-Content -Raw -LiteralPath $credFile).Trim())
