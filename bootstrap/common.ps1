# Shared helpers for the AES r23 reviewer-gate bootstrap scripts.
$ErrorActionPreference = "Stop"

function Write-Utf8Json {
    param([Parameter(Mandatory=$true)][string]$Path, [Parameter(Mandatory=$true)]$Obj, [int]$Depth = 12)
    $dir = Split-Path -Parent $Path
    if ($dir) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    $tmp = "$Path.tmp"
    [System.IO.File]::WriteAllText($tmp, (($Obj | ConvertTo-Json -Depth $Depth) + "`n"),
        [System.Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmp -Destination $Path -Force
}

function Read-Utf8Json {
    param([Parameter(Mandatory=$true)][string]$Path)
    return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function ConvertTo-Hashtable {
    param($Value)
    if ($null -eq $Value) { return $null }
    if ($Value -is [System.Collections.IDictionary]) {
        $h = @{}
        foreach ($k in $Value.Keys) { $h[$k] = ConvertTo-Hashtable $Value[$k] }
        return $h
    }
    if ($Value -is [pscustomobject]) {
        $h = @{}
        foreach ($p in $Value.PSObject.Properties) { $h[$p.Name] = ConvertTo-Hashtable $p.Value }
        return $h
    }
    if ($Value -is [System.Collections.IEnumerable] -and $Value -isnot [string]) {
        $arr = @()
        foreach ($x in $Value) { $arr += ,(ConvertTo-Hashtable $x) }
        return $arr
    }
    return $Value
}

function Test-Elevated {
    $p = [Security.Principal.WindowsPrincipal]::new(
        [Security.Principal.WindowsIdentity]::GetCurrent())
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-Domain {
    return $env:COMPUTERNAME
}

function Ensure-Dir {
    param([Parameter(Mandatory=$true)][string]$Path)
    New-Item -ItemType Directory -Force -Path $Path | Out-Null
}

function Get-SidBytes {
    param([Parameter(Mandatory=$true)][Security.Principal.SecurityIdentifier]$Sid)
    $bytes = [byte[]]::new($Sid.BinaryLength)
    $Sid.GetBinaryForm($bytes, 0)
    return $bytes
}

if (-not ("AesLsaRights" -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class AesLsaRights {
    [StructLayout(LayoutKind.Sequential)]
    struct LSA_UNICODE_STRING { public ushort Length; public ushort MaximumLength; public IntPtr Buffer; }
    [StructLayout(LayoutKind.Sequential)]
    struct LSA_OBJECT_ATTRIBUTES {
        public int Length; public IntPtr RootDirectory; public IntPtr ObjectName;
        public uint Attributes; public IntPtr SecurityDescriptor; public IntPtr SecurityQualityOfService;
    }
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern uint LsaOpenPolicy(IntPtr SystemName, ref LSA_OBJECT_ATTRIBUTES ObjectAttributes,
                                     uint DesiredAccess, out IntPtr PolicyHandle);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern uint LsaAddAccountRights(IntPtr PolicyHandle, byte[] AccountSid,
                                           LSA_UNICODE_STRING[] UserRights, uint CountOfRights);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern uint LsaRemoveAccountRights(IntPtr PolicyHandle, byte[] AccountSid,
                                              bool AllRights, LSA_UNICODE_STRING[] UserRights,
                                              uint CountOfRights);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern uint LsaEnumerateAccountRights(IntPtr PolicyHandle, byte[] AccountSid,
                                                 out IntPtr UserRights, out uint CountOfRights);
    [DllImport("advapi32.dll")] static extern uint LsaFreeMemory(IntPtr Buffer);
    [DllImport("advapi32.dll")] static extern uint LsaClose(IntPtr ObjectHandle);
    [DllImport("advapi32.dll")] static extern uint LsaNtStatusToWinError(uint Status);
    static LSA_UNICODE_STRING MakeString(string value) {
        LSA_UNICODE_STRING s = new LSA_UNICODE_STRING();
        s.Buffer = Marshal.StringToHGlobalUni(value);
        s.Length = (ushort)(value.Length * 2);
        s.MaximumLength = (ushort)((value.Length + 1) * 2);
        return s;
    }
    static IntPtr Open() {
        LSA_OBJECT_ATTRIBUTES oa = new LSA_OBJECT_ATTRIBUTES();
        oa.Length = Marshal.SizeOf(typeof(LSA_OBJECT_ATTRIBUTES));
        IntPtr handle;
        uint st = LsaOpenPolicy(IntPtr.Zero, ref oa, 0x00000810, out handle);
        if (st != 0) throw new Exception("LsaOpenPolicy:" + LsaNtStatusToWinError(st));
        return handle;
    }
    public static void AddRight(byte[] sid, string right) {
        IntPtr h = Open();
        try {
            LSA_UNICODE_STRING[] arr = new LSA_UNICODE_STRING[] { MakeString(right) };
            uint st = LsaAddAccountRights(h, sid, arr, 1);
            if (st != 0) throw new Exception("LsaAddAccountRights:" + right + ":" + LsaNtStatusToWinError(st));
        } finally { LsaClose(h); }
    }
    public static void RemoveRight(byte[] sid, string right) {
        IntPtr h = Open();
        try {
            LSA_UNICODE_STRING[] arr = new LSA_UNICODE_STRING[] { MakeString(right) };
            uint st = LsaRemoveAccountRights(h, sid, false, arr, 1);
            uint w = LsaNtStatusToWinError(st);
            if (st != 0 && w != 1332 && w != 1337) throw new Exception("LsaRemoveAccountRights:" + right + ":" + w);
        } finally { LsaClose(h); }
    }
    public static string[] Enumerate(byte[] sid) {
        IntPtr h = Open();
        try {
            IntPtr ptr; uint count;
            uint st = LsaEnumerateAccountRights(h, sid, out ptr, out count);
            uint w = LsaNtStatusToWinError(st);
            if (st != 0) {
                if (w == 2 || w == 0) return new string[0];
                throw new Exception("LsaEnumerateAccountRights:" + w);
            }
            var list = new List<string>();
            try {
                int size = Marshal.SizeOf(typeof(LSA_UNICODE_STRING));
                for (int i = 0; i < count; i++) {
                    LSA_UNICODE_STRING s = (LSA_UNICODE_STRING)Marshal.PtrToStructure(
                        new IntPtr(ptr.ToInt64() + i * size), typeof(LSA_UNICODE_STRING));
                    list.Add(Marshal.PtrToStringUni(s.Buffer, s.Length / 2));
                }
            } finally { LsaFreeMemory(ptr); }
            return list.ToArray();
        } finally { LsaClose(h); }
    }
}
"@
}

function Grant-ResetAcl {
    param([string]$Path, [string[]]$Rules, [string[]]$RemovePrincipals = @(), [switch]$NoInheritance)
    $args = @($Path)
    if ($NoInheritance) { $args += "/inheritance:r" }
    if ($RemovePrincipals.Count -gt 0) {
        $args += "/remove:g"
        foreach ($p in $RemovePrincipals) { if ($p) { $args += $p } }
    }
    foreach ($r in $Rules) {
        $args += "/grant:r"
        $args += $r
    }
    $out = & icacls.exe @args 2>&1
    if ($LASTEXITCODE -ne 0) { throw "ICACLS_FAILED:${Path}:$($out -join ' ')" }
}

function Deny-GroupWrite {
    param([string]$Path, [string]$Group, [string]$Rights = "(OI)(CI)(WD,AD,WEA,WA,DE,DC,WDAC,WO)")
    $out = & icacls.exe $Path /deny "${Group}:$Rights" 2>&1
    if ($LASTEXITCODE -ne 0) { throw "ICACLS_DENY_FAILED:${Path}:$($out -join ' ')" }
}

function Get-AclText {
    param([string]$Path)
    return (& icacls.exe $Path | Out-String)
}

function Set-ReviewerLogonRights {
    param([string]$Account, [string]$Domain)
    $acct = Get-LocalUser -Name $Account -ErrorAction Stop
    $sid = [Security.Principal.SecurityIdentifier]$acct.SID
    $bytes = Get-SidBytes $sid
    [AesLsaRights]::AddRight($bytes, "SeBatchLogonRight")
    [AesLsaRights]::AddRight($bytes, "SeDenyInteractiveLogonRight")
    [AesLsaRights]::AddRight($bytes, "SeDenyRemoteInteractiveLogonRight")
    [AesLsaRights]::AddRight($bytes, "SeDenyNetworkLogonRight")
    foreach ($r in @("SeInteractiveLogonRight", "SeRemoteInteractiveLogonRight",
                     "SeServiceLogonRight", "SeDenyBatchLogonRight")) {
        [AesLsaRights]::RemoveRight($bytes, $r)
    }
}

function Get-ReviewerLogonRights {
    param([string]$Account)
    $acct = Get-LocalUser -Name $Account -ErrorAction Stop
    $bytes = Get-SidBytes ([Security.Principal.SecurityIdentifier]$acct.SID)
    return @([AesLsaRights]::Enumerate($bytes) | Sort-Object)
}

function Ensure-StandardMembership {
    param([string]$Account, [string]$Domain, [string]$ReviewerGroup)
    $want = @("Users", $ReviewerGroup)
    foreach ($g in Get-LocalGroup) {
        $in = $false
        try {
            $in = @(Get-LocalGroupMember -Group $g.Name -ErrorAction SilentlyContinue |
                    Where-Object { $_.Name -eq "${Domain}\${Account}" }).Count -gt 0
        } catch {
            if ($g.Name -eq $ReviewerGroup) {
                try { Add-LocalGroupMember -Group $ReviewerGroup -Member "${Domain}\${Account}" -ErrorAction SilentlyContinue } catch {}
                $in = $true
            }
        }
        if ($in -and ($g.Name -notin $want)) {
            Remove-LocalGroupMember -Group $g.Name -Member "${Domain}\${Account}" -ErrorAction SilentlyContinue
        }
    }
    foreach ($w in $want) {
        try { Add-LocalGroupMember -Group $w -Member "${Domain}\${Account}" -ErrorAction SilentlyContinue } catch {}
    }
}

function Get-AccountGroups {
    param([string]$Account, [string]$Domain)
    $groups = @()
    foreach ($g in Get-LocalGroup) {
        try {
            if (@(Get-LocalGroupMember -Group $g.Name -ErrorAction SilentlyContinue |
                  Where-Object { $_.Name -eq "${Domain}\${Account}" }).Count -gt 0) {
                $groups += $g.Name
            }
        } catch {}
    }
    return @($groups | Sort-Object)
}
