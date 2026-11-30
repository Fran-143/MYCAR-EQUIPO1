# Valida el workflow de backup Neon SIN conectar a Neon ni imprimir secretos.
# Uso: powershell -ExecutionPolicy Bypass -File scripts/ops/validar_workflow_backup.ps1
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$wf = Join-Path $root ".github\workflows\mycar-backup-neon.yml"
$docs = @(
    (Join-Path $root "docs\ops\BACKUP_ACTIVACION.md"),
    (Join-Path $root "docs\ops\BACKUP_RETENCION.md"),
    (Join-Path $root "docs\ops\BACKUP_R2_SETUP.md"),
    (Join-Path $root "docs\ops\BACKUP_SUPABASE_PLAN.md"),
    (Join-Path $root "docs\ops\BACKUP_LOCAL_VAULT.md"),
    (Join-Path $root "docs\ops\BACKUP_COSTO_CERO.md")
)
$syncLocal = Join-Path $root "scripts\ops\sync_local_backup_vault.ps1"
$taskReg = Join-Path $root "scripts\ops\register_local_vault_task.ps1"
if (!(Test-Path -LiteralPath $syncLocal)) { throw "Falta $syncLocal" }
if (!(Test-Path -LiteralPath $taskReg)) { throw "Falta $taskReg" }
$vaultScript = Join-Path $root "scripts\ops\backup_vault_retention.py"
$watchdogEval = Join-Path $root "scripts\ops\backup_watchdog_eval.py"
$vaultTest = Join-Path $root "scripts\ops\test_backup_vault_retention.py"
$watchdogWf = Join-Path $root ".github\workflows\mycar-backup-watchdog.yml"
if (!(Test-Path -LiteralPath $vaultScript)) { throw "Falta $vaultScript" }
if (!(Test-Path -LiteralPath $watchdogEval)) { throw "Falta $watchdogEval" }
if (!(Test-Path -LiteralPath $vaultTest)) { throw "Falta $vaultTest" }
if (!(Test-Path -LiteralPath $watchdogWf)) { throw "Falta $watchdogWf" }

if (!(Test-Path -LiteralPath $wf)) { throw "No existe $wf" }
foreach ($d in $docs) {
    if (!(Test-Path -LiteralPath $d)) { throw "Falta doc requerida: $d" }
}

$raw = Get-Content -LiteralPath $wf -Raw -Encoding utf8
# URI real con userinfo (no el texto del validador embebido).
if ($raw -match '(?i)postgresql://[A-Za-z0-9_._%+-]+:[^@\s\"'']+@') {
    throw "FAIL: URI postgresql con credenciales en workflow"
}
if ($raw -match '(?i)echo\s+.*PGPASSWORD|printf\s+.*PGPASSWORD') { throw "FAIL: posible impresión de PGPASSWORD" }
$agePrivMarker = 'AGE-SECRET' + '-KEY-1'
if ($raw.Contains($agePrivMarker)) { throw "FAIL: clave privada age en workflow" }

# Schedule: únicamente el cron autorizado (domingo 01:17 Lima = 06:17 UTC).
$cronAuth = '17 6 * * 0'
if ($raw -notmatch '(?m)^\s*schedule\s*:') { throw "FAIL: falta schedule semanal" }
if ($raw -notmatch [regex]::Escape("`"$cronAuth`"")) { throw "FAIL: cron no autorizado (esperado `"$cronAuth`")" }
# Rechazar otros crons literales comunes si aparecen además del autorizado.
$cronMatches = [regex]::Matches($raw, 'cron:\s*"([^"]+)"')
foreach ($m in $cronMatches) {
    if ($m.Groups[1].Value -ne $cronAuth) {
        throw "FAIL: cron extra no autorizado: $($m.Groups[1].Value)"
    }
}

if ($raw -notmatch 'AUTORIZADO') { throw "FAIL: falta puerta AUTORIZADO" }
if ($raw -notmatch 'destino') { throw "FAIL: falta input destino" }
if ($raw -notmatch 'retention-days:\s*35') { throw "FAIL: retention-days esperado 35" }
if ($raw -notmatch '\*\.sql\.age') { throw "FAIL: artifact debe incluir *.sql.age" }
if ($raw -match '(?m)^\s+out/\*\.sql\s*$') { throw "FAIL: artifact incluye out/*.sql en claro" }
if ($raw -notmatch 'shred|rm -f "\$SRC"') { throw "FAIL: falta borrado del SQL en claro tras cifrar" }
if ($raw -notmatch 'sha256sum -c') { throw "FAIL: falta verificación checksum de age" }
if ($raw -notmatch 'MYCAR_BACKUP_R2_ENABLED') { throw "FAIL: falta gate MYCAR_BACKUP_R2_ENABLED" }
if ($raw -notmatch 'backup_vault_retention\.py') { throw "FAIL: falta step vault retention" }
# R2 no debe estar hard-coded activo
if ($raw -match '(?m)MYCAR_BACKUP_R2_ENABLED:\s*[''"]?true[''"]?\s*$') {
    throw "FAIL: R2 no debe hardcodearse enabled=true en el YAML"
}

Write-Host "VALIDATE_OK: workflow + docs; cron $cronAuth; puerta AUTORIZADO; artifact solo .age; R2 opcional off"
exit 0
