# Almacena o elimina URL+secret de backup Supabase en Windows Credential Manager (CredWrite).
# NUNCA escribe secretos en el repo ni en el vault.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/store_supabase_backup_credential.ps1
#   ... -Remove
param(
    [string]$Target = "MyCar/SupabaseStorageBackup",
    [switch]$Remove,
    [switch]$WhatIfShow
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
      c.Persist = 2; // LOCAL_MACHINE / ENTERPRISE → use 1 = SESSION? 2 = LOCAL_MACHINE
      // CRED_PERSIST_LOCAL_MACHINE = 2; CRED_PERSIST_ENTERPRISE = 3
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
    Write-Host "Would store CRED_TYPE_GENERIC target=$Target via CredWrite (URL=user, secret=blob)"
    exit 0
}

$url = Read-Host "Supabase project URL (https://....supabase.co)"
if ([string]::IsNullOrWhiteSpace($url)) { throw "URL vacía" }
$url = $url.Trim().TrimEnd("/")

$sec = Read-Host "Supabase backup secret (input hidden)" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try {
    $secret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}
if ([string]::IsNullOrWhiteSpace($secret)) { throw "Secret vacío" }
if (-not ($secret.StartsWith("sb_secret_") -or $secret.StartsWith("eyJ"))) {
    throw "Formato de secret no aceptado"
}

[MyCarCredUtil]::WriteGeneric($Target, $url, $secret)
$secret = $null
$sec = $null
[GC]::Collect()

Write-Host "OK stored in Windows Credential Manager: $Target"
Write-Host "Not written to Git, disk vault, or shell history as plaintext file."
