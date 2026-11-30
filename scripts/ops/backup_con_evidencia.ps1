# Wrapper de backup Neon con evidencia de ejecución (sin imprimir PII ni passwords).
# Invoca scripts/neon_backup_full.ps1 y escribe un registro en LOCALAPPDATA.
param(
    [string]$EnvFile,
    [string]$EvidenceDir = ""
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $EvidenceDir) { $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence" }
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$stampStart = Get-Date -Format "yyyyMMdd_HHmmss"
$log = Join-Path $EvidenceDir "backup_run_$stampStart.log"
$backupScript = Join-Path $raiz "scripts\neon_backup_full.ps1"
if (!(Test-Path $backupScript)) { throw "No existe $backupScript" }

"start_utc=$((Get-Date).ToUniversalTime().ToString('o'))" | Set-Content $log -Encoding utf8
try {
    if ($EnvFile) {
        & $backupScript -EnvFile $EnvFile *>> $log
    } else {
        & $backupScript *>> $log
    }
    $code = $LASTEXITCODE
    if ($null -eq $code) { $code = 0 }
    "exit_code=$code" | Add-Content $log
    "end_utc=$((Get-Date).ToUniversalTime().ToString('o'))" | Add-Content $log
    # Buscar stamp más reciente en neon-backups
    $bakDir = Join-Path $env:LOCALAPPDATA "MyCar\neon-backups"
    $meta = Get-ChildItem $bakDir -Filter "*.meta.txt" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($meta) {
        "latest_meta=$($meta.FullName)" | Add-Content $log
        "latest_meta_bytes=$($meta.Length)" | Add-Content $log
    }
    Write-Host "BACKUP_EVIDENCE log=$log"
    if ($code -ne 0) { exit $code }
} catch {
    "error=$($_.Exception.Message)" | Add-Content $log
    Write-Host "BACKUP FAIL (ver log; no se imprime contenido SQL)"
    exit 1
}
