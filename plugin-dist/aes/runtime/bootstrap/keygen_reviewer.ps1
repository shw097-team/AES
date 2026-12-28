#Requires -Version 5.1
param(
    [Parameter(Mandatory=$true)][ValidateSet("R1","R2")][string]$Role,
    [string]$Account,
    [string]$KeyName,
    [string]$ProgramRoot
)
$ErrorActionPreference = "Stop"
if (-not $ProgramRoot) { $ProgramRoot = Join-Path $env:ProgramData "AES" }
if (-not $Account) { $Account = "AESReviewer$Role" }
if (-not $KeyName) { $KeyName = "$Account-r23-20261227" }
$outDir = Join-Path $ProgramRoot "review-output\$Role"
$outFile = Join-Path $outDir "public-key.json"

function Write-Failure([string]$code) {
    $obj = @{ ok = $false; error = $code; role = $Role; account = $Account;
              at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ") }
    $p = Join-Path $outDir "keygen-error.json"
    [System.IO.File]::WriteAllText($p, ($obj | ConvertTo-Json -Depth 5), [System.Text.UTF8Encoding]::new($false))
    exit 2
}

try {
    $who = [Security.Principal.WindowsIdentity]::GetCurrent()
    $whoName = $who.Name
    if ($env:USERNAME -ine $Account) { Write-Failure "WRONG_ACCOUNT:$($env:USERNAME)"; }
    if ($whoName -notlike "*\$Account") { Write-Failure "WRONG_IDENTITY:$whoName"; }

    $provider = [System.Security.Cryptography.CngProvider]::MicrosoftSoftwareKeyStorageProvider
    $alg = [System.Security.Cryptography.CngAlgorithm]::ECDsaP256
    $existed = $false
    try {
        $key = [System.Security.Cryptography.CngKey]::Open($KeyName, $provider)
        $existed = $true
    } catch {
        $cp = New-Object System.Security.Cryptography.CngKeyCreationParameters
        $cp.Provider = $provider
        $cp.ExportPolicy = [System.Security.Cryptography.CngExportPolicies]::None
        $cp.KeyUsage = [System.Security.Cryptography.CngKeyUsages]::Signing
        $key = [System.Security.Cryptography.CngKey]::Create($alg, $KeyName, $cp)
    }
    $ecdsa = New-Object System.Security.Cryptography.ECDsaCng($key)
    $ecdsa.HashAlgorithm = [System.Security.Cryptography.CngAlgorithm]::Sha256
    $q = $ecdsa.ExportParameters($false)

    function Pad-32([byte[]]$b) {
        if ($b.Length -eq 32) { return $b }
        if ($b.Length -gt 32) { throw "COORD_TOO_LONG" }
        $out = New-Object byte[] 32
        [Array]::Copy($b, 0, $out, 32 - $b.Length, $b.Length)
        return $out
    }
    $x = Pad-32 $q.Q.X
    $y = Pad-32 $q.Q.Y
    # SubjectPublicKeyInfo DER for prime256v1 + uncompressed point.
    $prefix = [byte[]](0x30,0x59,0x30,0x13,0x06,0x07,0x2A,0x86,0x48,0xCE,0x3D,0x02,0x01,
                       0x06,0x08,0x2A,0x86,0x48,0xCE,0x3D,0x03,0x01,0x07,
                       0x03,0x42,0x00,0x04)
    $spki = New-Object byte[] 91
    [Array]::Copy($prefix, 0, $spki, 0, $prefix.Length)
    [Array]::Copy($x, 0, $spki, $prefix.Length, 32)
    [Array]::Copy($y, 0, $spki, $prefix.Length + 32, 32)
    $b64 = [Convert]::ToBase64String($spki)
    $lines = @()
    for ($i = 0; $i -lt $b64.Length; $i += 64) {
        $lines += $b64.Substring($i, [Math]::Min(64, $b64.Length - $i))
    }
    $pem = "-----BEGIN PUBLIC KEY-----`n" + ($lines -join "`n") + "`n-----END PUBLIC KEY-----`n"
    $sha = [System.Security.Cryptography.SHA256]::Create().ComputeHash($spki)
    $thumb = ([BitConverter]::ToString($sha)).Replace("-", "").ToLowerInvariant()

    # Prove non-exportability: any private export must be denied by CNG.
    $privateExportDenied = $false
    $exportError = ""
    try {
        $blob = $key.Export([System.Security.Cryptography.CngKeyBlobFormat]::Pkcs8PrivateBlob)
        if ($blob -and $blob.Length -gt 0) {
            $privateExportDenied = $false
            $blob = $null
        }
    } catch {
        $privateExportDenied = $true
        $exportError = $_.Exception.Message
    }
    if (-not $privateExportDenied) {
        $key.Delete()
        Write-Failure "PRIVATE_KEY_EXPORT_SUCCEEDED_ABORT"
    }

    $challenge = "AES r23 reviewer key self-test $Account $KeyName"
    $challengeBytes = [Text.Encoding]::UTF8.GetBytes($challenge)
    $sig = $ecdsa.SignData($challengeBytes)
    $sigB64 = [Convert]::ToBase64String($sig)
    $chalSha = [BitConverter]::ToString(
        [System.Security.Cryptography.SHA256]::Create().ComputeHash($challengeBytes)
    ).Replace("-", "").ToLowerInvariant()

    $doc = @{
        schema_version = 1
        kind = "AES_REVIEWER_CNG_PUBLIC_KEY"
        created_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        role = $Role
        account = $Account
        os_identity = $whoName
        os_sid = $who.User.Value
        key_name = $KeyName
        key_provider = "Microsoft Software Key Storage Provider"
        algorithm = "ECDSA_P256"
        key_usage = "Signing"
        export_policy = "None"
        non_exportable = $true
        key_reused = $existed
        private_export_attempted = $true
        private_export_denied = $privateExportDenied
        private_export_error = $exportError
        public_key_pem = $pem
        key_thumbprint = $thumb
        spki_sha256 = $thumb
        spki_b64 = $b64
        test_challenge = $challenge
        test_challenge_sha256 = $chalSha
        test_signature_algorithm = "ECDSA-P256-SHA256"
        test_signature_b64 = $sigB64
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
    }
    $json = ($doc | ConvertTo-Json -Depth 8) + "`n"
    $enc = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($outFile, $json, $enc)
    $tmpOld = $outFile + ".tmp"
    if (Test-Path -LiteralPath $tmpOld) {
        try { Remove-Item -LiteralPath $tmpOld -Force } catch {}
    }
    $ecdsa.Dispose()
    $key.Dispose()
    exit 0
} catch {
    $where = ""
    try { $where = " @line $($_.InvocationInfo.ScriptLineNumber): $($_.InvocationInfo.Line)" } catch {}
    Write-Failure ("EXCEPTION:" + $_.Exception.Message + $where)
}
