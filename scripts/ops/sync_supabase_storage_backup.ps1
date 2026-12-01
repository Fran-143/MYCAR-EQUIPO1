# Sync local de Supabase Storage → C:\Proyectos\MyCarSecure\SupabaseStorage
# Independiente del vault Neon. Real mode OFF salvo -AllowReal (requiere autorización).
#
#   # Solo inventario dry-run (aún requiere -AllowReal + credencial; NO usar hasta autorizar datos)
#   # Pruebas sintéticas:
#   python scripts/ops/test_supabase_storage_backup.py
#
#   # Real (SOLO tras autorización explícita del operador):
#   powershell -File scripts/ops/sync_supabase_storage_backup.ps1 -AllowReal -DryRun
#   powershell -File scripts/ops/sync_supabase_storage_backup.ps1 -AllowReal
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

# CredWrite helper (misma API que store_*)
$credApi = @"
using System;
using System.Runtime.InteropServices;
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
}
"@
if (-not ([System.Management.Automation.PSTypeName]'MyCarCredUtilRead').Type) {
    Add-Type -TypeDefinition $credApi -ErrorAction Stop
}

$argList = @(
    $py,
    "--vault-root", $VaultRoot,
    "--max-run-bytes", "$MaxRunBytes",
    "--max-month-bytes", "$MaxMonthBytes"
)
if ($DryRun) { $argList += "--dry-run" }
if ($ApplyAcl) {
    $argList += "--apply-acl"
    # ACL fallará con exit 5 si no se puede proteger el vault (no continuar en silencio)
}

if ($Synthetic) {
    $argList += "--synthetic"
    $argList += "--use-synthetic-crypto"
} elseif ($AllowReal) {
    $pair = [MyCarCredUtilRead]::ReadGeneric($CredentialTarget)
    $env:MYCAR_SUPABASE_BACKUP_URL = $pair[0]
    $env:MYCAR_SUPABASE_BACKUP_SECRET = $pair[1]
    $argList += "--allow-real"
    if (-not [string]::IsNullOrWhiteSpace($AgeRecipient)) {
        $argList += @("--age-recipient", $AgeRecipient)
    } elseif (-not [string]::IsNullOrWhiteSpace($env:MYCAR_SUPABASE_AGE_RECIPIENT)) {
        $argList += @("--age-recipient", $env:MYCAR_SUPABASE_AGE_RECIPIENT)
    } else {
        throw "Falta AgeRecipient / MYCAR_SUPABASE_AGE_RECIPIENT para cifrado age real"
    }
    if (-not [string]::IsNullOrWhiteSpace($AgeIdentity)) {
        $argList += @("--age-identity", $AgeIdentity)
    }
} else {
    Write-Host "REFUSE: ni -Synthetic ni -AllowReal. Pruebas: python scripts/ops/test_supabase_storage_backup.py"
    Write-TaskLog "REFUSE_NO_MODE"
    exit 2
}

Write-Host "VaultRoot=$VaultRoot DryRun=$DryRun AllowReal=$AllowReal Synthetic=$Synthetic"
Write-TaskLog "START dry_run=$DryRun allow_real=$AllowReal synthetic=$Synthetic"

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
    Remove-Item Env:MYCAR_SUPABASE_BACKUP_SECRET -ErrorAction SilentlyContinue
}

if ($code -ne 0) {
    Write-TaskLog "FAIL exit=$code"
    exit $code
}
Write-TaskLog "OK exit=$code"
exit 0
