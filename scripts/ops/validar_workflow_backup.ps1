# Valida el workflow de backup Neon SIN conectar a Neon ni imprimir secretos.
# Uso: pwsh scripts/ops/validar_workflow_backup.ps1
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$wf = Join-Path $root ".github\workflows\mycar-backup-neon.yml"
$docs = @(
    (Join-Path $root "docs\ops\BACKUP_ACTIVACION.md"),
    (Join-Path $root "docs\ops\BACKUP_RETENCION.md")
)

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
if ($raw -match '(?m)^\s*schedule\s*:') { throw "FAIL: schedule activo (debe estar comentado)" }
if ($raw -notmatch 'AUTORIZADO') { throw "FAIL: falta puerta AUTORIZADO" }
if ($raw -notmatch 'destino') { throw "FAIL: falta input destino" }
if ($raw -notmatch 'retention-days:\s*35') { throw "FAIL: retention-days esperado 35" }
if ($raw -notmatch '\*\.sql\.age') { throw "FAIL: artifact debe incluir *.sql.age" }
# No subir SQL en claro en el path del artifact
if ($raw -match '(?m)^\s+out/\*\.sql\s*$') { throw "FAIL: artifact incluye out/*.sql en claro" }
if ($raw -notmatch 'shred|rm -f "\$SRC"') { throw "FAIL: falta borrado del SQL en claro tras cifrar" }

Write-Host "VALIDATE_OK: workflow + docs presentes; schedule off; puerta AUTORIZADO; artifact solo .age"
exit 0
