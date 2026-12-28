#Requires -Version 5.1
param(
    [Parameter(Mandatory=$true)][ValidateSet("R1","R2")][string]$Role,
    [Parameter(Mandatory=$true)][string]$Account,
    [Parameter(Mandatory=$true)][string]$KeyName,
    [Parameter(Mandatory=$true)][string]$PayloadFile,
    [Parameter(Mandatory=$true)][string]$OutFile
)
$ErrorActionPreference = "Stop"
try {
    $who = [Security.Principal.WindowsIdentity]::GetCurrent()
    if ($env:USERNAME -ine $Account) { throw "WRONG_ACCOUNT" }
    if ($who.Name -notlike "*\$Account") { throw "WRONG_IDENTITY" }
    $provider = [System.Security.Cryptography.CngProvider]::MicrosoftSoftwareKeyStorageProvider
    $key = [System.Security.Cryptography.CngKey]::Open($KeyName, $provider)
    $ecdsa = New-Object System.Security.Cryptography.ECDsaCng($key)
    $ecdsa.HashAlgorithm = [System.Security.Cryptography.CngAlgorithm]::Sha256
    $payload = [System.IO.File]::ReadAllBytes($PayloadFile)
    $sig = $ecdsa.SignData($payload)
    $sigB64 = [Convert]::ToBase64String($sig)
    $payloadSha = [BitConverter]::ToString(
        [System.Security.Cryptography.SHA256]::Create().ComputeHash($payload)
    ).Replace("-", "").ToLowerInvariant()
    $doc = @{
        schema_version = 1
        kind = "AES_REVIEWER_SIGNATURE"
        role = $Role
        account = $Account
        os_identity = $who.Name
        key_name = $KeyName
        algorithm = "ECDSA-P256-SHA256"
        signature_format = "DOTNET_ECDSA_CNG_SIGNDATA_SHA256"
        payload_sha256 = $payloadSha
        signature_b64 = $sigB64
        signed_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        claim_ceiling = "TEST_ENV_ONLY"
        host_authenticity_verified = $false
    }
    $enc = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($OutFile, ($doc | ConvertTo-Json -Depth 6) + "`n", $enc)
    $ecdsa.Dispose()
    $key.Dispose()
    exit 0
} catch {
    $err = @{ ok = $false; error = $_.Exception.Message; role = $Role; account = $Account }
    try {
        [System.IO.File]::WriteAllText($OutFile, ($err | ConvertTo-Json -Depth 4),
            [System.Text.UTF8Encoding]::new($false))
    } catch {}
    exit 2
}
