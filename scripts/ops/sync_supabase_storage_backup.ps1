# Sync local de Supabase Storage → C:\Proyectos\MyCarSecure\SupabaseStorage
# Independiente del vault Neon. Modo A′ (auth_user + publishable + refresh_token).
# Real mode OFF salvo -AllowReal (requiere autorización). Sin service_role.
#
#   python scripts/ops/test_supabase_storage_backup.py
#   powershell -File scripts/ops/sync_supabase_storage_backup.ps1 -Synthetic
#   # Real (SOLO tras autorización explícita):
#   powershell -File scripts/ops/sync_supabase_storage_backup.ps1 -AllowReal -DryRun
param(
    [string]$VaultRoot = "C:\Proyectos\MyCarSecure\SupabaseStorage",
    [string]$RepoRoot = "",
    [string]$CredentialTarget = "MyCar/SupabaseStorageBackup",
    [string]$AgeRecipient = "",
    [string]$AgeIdentity = "",
    [int]$MaxRunBytes = 262144000,      # 250 MiB
    [int]$MaxMonthBytes = 1073741824,  # 1 GiB
    [switch]$DryRun,
    [switch]$AllowReal,
    [switch]$ApplyAcl,
    [switch]$Synthetic
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}
$py = Join-Path $RepoRoot "scripts\ops\supabase_storage_backup.py"
if (!(Test-Path -LiteralPath $py)) { throw "Falta $py" }

New-Item -ItemType Directory -Path $VaultRoot -Force | Out-Null
$logDir = Join-Path $VaultRoot "registry"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$logFile = Join-Path $logDir "task_scheduler.log"

function Write-TaskLog([string]$msg) {
    Add-Content -LiteralPath $logFile -Value ((Get-Date -Format o) + " " + $msg)
}

$credApi = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class MyCarCredUtilRead {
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
      c.Type = 1;
      c.TargetName = target;
      c.UserName = user;
      c.CredentialBlob = blob;
      c.CredentialBlobSize = byteArray.Length;
      c.Persist = 2;
      if (!CredWrite(ref c, 0))
        throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    } finally { Marshal.FreeHGlobal(blob); }
  }
}
"@
if (-not ([System.Management.Automation.PSTypeName]'MyCarCredUtilRead').Type) {
    Add-Type -TypeDefinition $credApi -ErrorAction Stop
}

$argList = @(
    $py,
    "--vault-root", $VaultRoot,
    "--max-run-bytes", "$MaxRunBytes",
    "--max-month-bytes", "$MaxMonthBytes",
    "--auth-mode", "auth_user"
)
if ($DryRun) { $argList += "--dry-run" }
if ($ApplyAcl) {
    $argList += "--apply-acl"
}

if ($Synthetic) {
    $argList += "--synthetic"
    $argList += "--use-synthetic-crypto"
} elseif ($AllowReal) {
    $pair = [MyCarCredUtilRead]::ReadGeneric($CredentialTarget)
    $projectUrl = $pair[0]
    $credBlob = $pair[1]
    if ($credBlob -match '^sb_secret_' -or ($credBlob.StartsWith("eyJ") -and $credBlob -notmatch '"kind"')) {
        throw "REFUSE: credencial legacy secret/JWT. Re-guarda con store_supabase_backup_credential.ps1 (auth_user)."
    }

    $refreshPy = Join-Path $RepoRoot "scripts\ops\supabase_backup_auth_user_refresh.py"
    if (!(Test-Path -LiteralPath $refreshPy)) { throw "Falta $refreshPy" }

    $env:MYCAR_SB_REFRESH_URL = $projectUrl
    $env:MYCAR_SB_REFRESH_BLOB = $credBlob
    try {
        $refreshOut = & py -3 $refreshPy 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "Refresh Auth fallo (exit=$LASTEXITCODE). Revisa Cred Manager localmente."
        }
        $sess = $refreshOut | ConvertFrom-Json
        $access = [string]$sess.access_token
        $newBlob = [string]$sess.credential_blob
        $publishable = [string]$sess.publishable
        if ([string]::IsNullOrWhiteSpace($access) -or [string]::IsNullOrWhiteSpace($publishable)) {
            throw "Refresh incompleto"
        }
        if ($newBlob -and $newBlob -ne $credBlob) {
            [MyCarCredUtilRead]::WriteGeneric($CredentialTarget, $projectUrl, $newBlob)
            Write-TaskLog "CRED_REFRESH_ROTATED"
        }
        $env:MYCAR_SUPABASE_BACKUP_URL = $projectUrl
        $env:MYCAR_SUPABASE_BACKUP_PUBLISHABLE = $publishable
        $env:MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN = $access
    } finally {
        Remove-Item Env:MYCAR_SB_REFRESH_URL -ErrorAction SilentlyContinue
        Remove-Item Env:MYCAR_SB_REFRESH_BLOB -ErrorAction SilentlyContinue
    }

    $argList += "--allow-real"
    if ($DryRun) {
        # Inventario sin descarga: no requiere age; crypto sintético solo para satisfacer CLI
        $argList += "--use-synthetic-crypto"
        Write-Host "DryRun inventory: no download, no age required"
    } elseif (-not [string]::IsNullOrWhiteSpace($AgeRecipient)) {
        $argList += @("--age-recipient", $AgeRecipient)
    } elseif (-not [string]::IsNullOrWhiteSpace($env:MYCAR_SUPABASE_AGE_RECIPIENT)) {
        $argList += @("--age-recipient", $env:MYCAR_SUPABASE_AGE_RECIPIENT)
    } else {
        throw "Falta AgeRecipient / MYCAR_SUPABASE_AGE_RECIPIENT para cifrado age real (no DryRun)"
    }
    if (-not $DryRun -and -not [string]::IsNullOrWhiteSpace($AgeIdentity)) {
        $argList += @("--age-identity", $AgeIdentity)
    }
} else {
    Write-Host "REFUSE: ni -Synthetic ni -AllowReal. Pruebas: python scripts/ops/test_supabase_storage_backup.py"
    Write-TaskLog "REFUSE_NO_MODE"
    exit 2
}

Write-Host "VaultRoot=$VaultRoot DryRun=$DryRun AllowReal=$AllowReal Synthetic=$Synthetic AuthMode=auth_user"
Write-TaskLog "START dry_run=$DryRun allow_real=$AllowReal synthetic=$Synthetic auth=auth_user"

$python = $null
foreach ($cand in @("py", "python")) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if ($cmd) { $python = $cand; break }
}
if (-not $python) { throw "Python no encontrado (py/python)" }

try {
    if ($python -eq "py") {
        & py -3 @argList
    } else {
        & python @argList
    }
    $code = $LASTEXITCODE
} finally {
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_URL -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_PUBLISHABLE -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_ACCESS_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_SECRET -ErrorAction SilentlyContinue
}

if ($code -ne 0) {
    Write-TaskLog "FAIL exit=$code"
    exit $code
}
Write-TaskLog "OK exit=$code"
exit 0
