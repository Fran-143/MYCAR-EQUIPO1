# M3 — UPDATE/DELETE RLS sobre objeto existente (AccessDenied; NoSuchKey no cuenta).
# Por defecto: solo keys m3-isolation-probe/.
# -AllowExistingTarget: permite el archivo más pequeño de cada bucket (post-check intacto).
param(
    [string]$CredentialTarget = "MyCar/SupabaseStorageBackup",
    [string]$RepoRoot = "",
    [switch]$AllowExistingTarget
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}

$credApi = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class MyCarCredUtilMut {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
  public struct CREDENTIAL {
    public int Flags; public int Type; public string TargetName; public string Comment;
    public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
    public int CredentialBlobSize; public IntPtr CredentialBlob; public int Persist;
    public int AttributeCount; public IntPtr Attributes; public string TargetAlias; public string UserName;
  }
  [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  public static extern bool CredRead(string target, int type, int reservedFlag, out IntPtr credentialPtr);
  [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  public static extern bool CredWrite(ref CREDENTIAL userCredential, uint flags);
  [DllImport("advapi32.dll", SetLastError = true)]
  public static extern bool CredFree(IntPtr cred);
  public static string[] ReadGeneric(string target) {
    IntPtr p;
    if (!CredRead(target, 1, 0, out p))
      throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    try {
      CREDENTIAL c = (CREDENTIAL)Marshal.PtrToStructure(p, typeof(CREDENTIAL));
      string secret = Marshal.PtrToStringUni(c.CredentialBlob, c.CredentialBlobSize / 2);
      return new string[] { c.UserName, secret };
    } finally { CredFree(p); }
  }
  public static void WriteGeneric(string target, string user, string secret) {
    byte[] byteArray = Encoding.Unicode.GetBytes(secret);
    IntPtr blob = Marshal.AllocHGlobal(byteArray.Length);
    try {
      Marshal.Copy(byteArray, 0, blob, byteArray.Length);
      CREDENTIAL c = new CREDENTIAL();
      c.Type = 1; c.TargetName = target; c.UserName = user;
      c.CredentialBlob = blob; c.CredentialBlobSize = byteArray.Length; c.Persist = 2;
      if (!CredWrite(ref c, 0))
        throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    } finally { Marshal.FreeHGlobal(blob); }
  }
}
"@
if (-not ([System.Management.Automation.PSTypeName]'MyCarCredUtilMut').Type) {
    Add-Type -TypeDefinition $credApi -ErrorAction Stop
}

$pair = [MyCarCredUtilMut]::ReadGeneric($CredentialTarget)
$projectUrl = $pair[0]
$credBlob = $pair[1]
$refreshPy = Join-Path $RepoRoot "scripts\ops\supabase_backup_auth_user_refresh.py"
$probePy = Join-Path $RepoRoot "scripts\ops\m3_supabase_mutation_probe.py"

$env:MYCAR_SB_REFRESH_URL = $projectUrl
$env:MYCAR_SB_REFRESH_BLOB = $credBlob
try {
    $refreshOut = & py -3 $refreshPy 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Refresh fallo: $refreshOut" }
    $sess = $refreshOut | ConvertFrom-Json
    if ($sess.credential_blob -and $sess.credential_blob -ne $credBlob) {
        [MyCarCredUtilMut]::WriteGeneric($CredentialTarget, $projectUrl, [string]$sess.credential_blob)
        Write-Host "Cred Manager: refresh_token rotated"
    }
    $env:MYCAR_SUPABASE_BACKUP_URL = $projectUrl
    $env:MYCAR_SUPABASE_BACKUP_PUBLISHABLE = [string]$sess.publishable
    $env:MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN = [string]$sess.access_token
} finally {
    Remove-Item Env:MYCAR_SB_REFRESH_URL -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SB_REFRESH_BLOB -ErrorAction SilentlyContinue
}

if ($AllowExistingTarget) {
    $env:MYCAR_M3_ALLOW_EXISTING_MUTATION_PROBE = "1"
    Write-Host "AllowExistingTarget=1 (post-check object_intact obligatorio)"
}

try {
    & py -3 $probePy
    $code = $LASTEXITCODE
} finally {
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_PUBLISHABLE -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_M3_ALLOW_EXISTING_MUTATION_PROBE -ErrorAction SilentlyContinue
}
exit $code
