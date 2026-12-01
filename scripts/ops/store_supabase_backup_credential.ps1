# Almacena credenciales A′ (auth_user) en Windows Credential Manager.
# NUNCA escribe secretos en el repo ni en el vault. No imprimas tokens en el chat.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/store_supabase_backup_credential.ps1
#   ... -Remove
#   ... -WhatIfShow
param(
    [string]$Target = "MyCar/SupabaseStorageBackup",
    [string]$RepoRoot = "",
    [switch]$Remove,
    [switch]$WhatIfShow,
    [switch]$BootstrapFromPassword
)

$ErrorActionPreference = "Stop"

$credApi = @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class MyCarCredUtil {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
  public struct CREDENTIAL {
    public int Flags;
    public int Type;
    public string TargetName;
    public string Comment;
    public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
    public int CredentialBlobSize;
    public IntPtr CredentialBlob;
    public int Persist;
    public int AttributeCount;
    public IntPtr Attributes;
    public string TargetAlias;
    public string UserName;
  }
  [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  public static extern bool CredWrite(ref CREDENTIAL userCredential, uint flags);
  [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  public static extern bool CredRead(string target, int type, int reservedFlag, out IntPtr credentialPtr);
  [DllImport("advapi32.dll", SetLastError = true)]
  public static extern bool CredFree(IntPtr cred);
  [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  public static extern bool CredDelete(string target, int type, int flags);

  public static void WriteGeneric(string target, string user, string secret) {
    byte[] byteArray = Encoding.Unicode.GetBytes(secret);
    IntPtr blob = Marshal.AllocHGlobal(byteArray.Length);
    try {
      Marshal.Copy(byteArray, 0, blob, byteArray.Length);
      CREDENTIAL c = new CREDENTIAL();
      c.Type = 1; // CRED_TYPE_GENERIC
      c.TargetName = target;
      c.UserName = user;
      c.CredentialBlob = blob;
      c.CredentialBlobSize = byteArray.Length;
      c.Persist = 2; // CRED_PERSIST_LOCAL_MACHINE
      if (!CredWrite(ref c, 0)) {
        throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
      }
    } finally {
      Marshal.FreeHGlobal(blob);
    }
  }

  public static bool DeleteGeneric(string target) {
    return CredDelete(target, 1, 0);
  }

  public static string[] ReadGeneric(string target) {
    IntPtr p;
    if (!CredRead(target, 1, 0, out p)) {
      throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    }
    try {
      CREDENTIAL c = (CREDENTIAL)Marshal.PtrToStructure(p, typeof(CREDENTIAL));
      string secret = Marshal.PtrToStringUni(c.CredentialBlob, c.CredentialBlobSize / 2);
      return new string[] { c.UserName, secret };
    } finally {
      CredFree(p);
    }
  }
}
"@

if (-not ([System.Management.Automation.PSTypeName]'MyCarCredUtil').Type) {
    Add-Type -TypeDefinition $credApi -ErrorAction Stop
}

if ($Remove) {
    [void][MyCarCredUtil]::DeleteGeneric($Target)
    Write-Host "Credential removed (if existed): $Target"
    exit 0
}

if ($WhatIfShow) {
    Write-Host "Would store CRED_TYPE_GENERIC target=$Target"
    Write-Host "  UserName = project URL (https://….supabase.co)"
    Write-Host "  Blob     = JSON kind=auth_user {publishable, refresh_token, user_id}"
    Write-Host "  Mode     = A' (NO sb_secret_ / service_role)"
    exit 0
}

function Read-SecurePlain([string]$Prompt) {
    $sec = Read-Host $Prompt -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}

$url = Read-Host "Supabase project URL (https://....supabase.co)"
if ([string]::IsNullOrWhiteSpace($url)) { throw "URL vacia" }
$url = $url.Trim().TrimEnd("/")
if (-not $url.ToLower().StartsWith("https://")) { throw "URL debe ser https://" }

$publishable = Read-SecurePlain "Publishable/anon key (hidden; NO secret)"
if ([string]::IsNullOrWhiteSpace($publishable)) { throw "Publishable vacia" }
if ($publishable.StartsWith("sb_secret_")) { throw "REFUSE: sb_secret_ prohibido en modo A'" }

$userId = ""
$refresh = ""

if ($BootstrapFromPassword) {
    $email = Read-Host "Backup Auth email"
    if ([string]::IsNullOrWhiteSpace($email)) { throw "Email vacio" }
    $password = Read-SecurePlain "Backup Auth password (hidden)"
    if ([string]::IsNullOrWhiteSpace($password)) { throw "Password vacia" }

    $pyHelper = Join-Path $RepoRoot "scripts\ops\supabase_backup_auth_user_bootstrap.py"
    if (!(Test-Path -LiteralPath $pyHelper)) {
        throw "Falta $pyHelper"
    }
    $env:MYCAR_SB_BOOTSTRAP_URL = $url
    $env:MYCAR_SB_BOOTSTRAP_PUBLISHABLE = $publishable
    $env:MYCAR_SB_BOOTSTRAP_EMAIL = $email.Trim()
    $env:MYCAR_SB_BOOTSTRAP_PASSWORD = $password
    try {
        $out = & py -3 $pyHelper 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "Bootstrap Auth fallo (exit=$LASTEXITCODE). Revisa email/password/publishable localmente."
        }
        $parsed = $out | ConvertFrom-Json
        $refresh = [string]$parsed.refresh_token
        $userId = [string]$parsed.user_id
        if ([string]::IsNullOrWhiteSpace($refresh)) { throw "Bootstrap sin refresh_token" }
    } finally {
        Remove-Item Env:MYCAR_SB_BOOTSTRAP_URL -ErrorAction SilentlyContinue
        Remove-Item Env:MYCAR_SB_BOOTSTRAP_PUBLISHABLE -ErrorAction SilentlyContinue
        Remove-Item Env:MYCAR_SB_BOOTSTRAP_EMAIL -ErrorAction SilentlyContinue
        Remove-Item Env:MYCAR_SB_BOOTSTRAP_PASSWORD -ErrorAction SilentlyContinue
        $password = $null
    }
} else {
    $refresh = Read-SecurePlain "refresh_token del usuario backup (hidden)"
    if ([string]::IsNullOrWhiteSpace($refresh)) { throw "refresh_token vacio" }
    $userId = (Read-Host "Backup user UUID (opcional)").Trim()
}

$blobObj = @{
    kind = "auth_user"
    publishable = $publishable
    refresh_token = $refresh
    user_id = $userId
}
$blob = ($blobObj | ConvertTo-Json -Compress)

[MyCarCredUtil]::WriteGeneric($Target, $url, $blob)

$publishable = $null
$refresh = $null
$blob = $null
$blobObj = $null
[GC]::Collect()

Write-Host "OK stored in Windows Credential Manager: $Target"
Write-Host "Mode: auth_user (A'). Not written to Git, vault, or chat."
Write-Host "Verify locally: Credential Manager → Windows Credentials → Generic $Target"
