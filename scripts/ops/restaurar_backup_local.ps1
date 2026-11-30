# Restaura un dump en PostgreSQL DESECHABLE (Docker). NUNCA apunta a Neon producción.
# Uso:
#   .\scripts\ops\restaurar_backup_local.ps1 -DumpFile "$env:LOCALAPPDATA\MyCar\neon-backups\neon_mycar_schema_XXXX.sql"
param(
    [Parameter(Mandatory = $true)][string]$DumpFile,
    [string]$ContainerName = "mycar-restore-drill",
    [int]$Port = 55432,
    [string]$EvidenceDir = ""
)
$ErrorActionPreference = "Stop"
if (!(Test-Path -LiteralPath $DumpFile)) { throw "No existe dump: $DumpFile" }
if (-not $EvidenceDir) { $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence" }
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = Join-Path $EvidenceDir "restore_drill_$stamp.log"

function Log([string]$m) {
    $line = "$(Get-Date -Format o) $m"
    Add-Content -Path $log -Value $line -Encoding utf8
    Write-Host $m
}

Log "INICIO restore drill dump=$([IO.Path]::GetFileName($DumpFile)) port=$Port"
# Limpieza contenedor previo (ignorar si no existe)
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
docker rm -f $ContainerName 2>&1 | Out-Null
$ErrorActionPreference = $prevEap
Log "Levantando Postgres 16 alpine desechable..."
docker run -d --name $ContainerName `
    -e POSTGRES_PASSWORD=restore_drill_only `
    -e POSTGRES_USER=mycar `
    -e POSTGRES_DB=mycar_restore `
    -p "${Port}:5432" `
    postgres:16-alpine | Out-Null
if ($LASTEXITCODE -ne 0) { throw "docker run falló (código $LASTEXITCODE)" }

# Esperar ready
$ready = $false
for ($i = 1; $i -le 30; $i++) {
    Start-Sleep -Seconds 2
    docker exec $ContainerName pg_isready -U mycar -d mycar_restore 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
}
if (-not $ready) { throw "Postgres desechable no quedó ready" }
Log "Postgres ready"

$dumpDir = Split-Path -Parent $DumpFile
$dumpName = Split-Path -Leaf $DumpFile
# Copiar dump al contenedor
docker cp $DumpFile "${ContainerName}:/tmp/$dumpName" | Out-Null
Log "Dump copiado al contenedor"

# Crear schema si es schema-only / full
docker exec -e PGPASSWORD=restore_drill_only $ContainerName `
    psql -U mycar -d mycar_restore -c "CREATE SCHEMA IF NOT EXISTS mycar;" | Out-Null

$ErrorActionPreference = "Continue"
$restoreOut = docker exec -e PGPASSWORD=restore_drill_only $ContainerName `
    psql -U mycar -d mycar_restore -v ON_ERROR_STOP=1 -f "/tmp/$dumpName" 2>&1
$restoreCode = $LASTEXITCODE
Add-Content $log ($restoreOut | Out-String)
$ErrorActionPreference = "Stop"

# Conteo tablas en schema mycar
$ErrorActionPreference = "Continue"
$tables = docker exec -e PGPASSWORD=restore_drill_only $ContainerName `
    psql -U mycar -d mycar_restore -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='mycar';" 2>&1
$ErrorActionPreference = "Stop"
$tables = (($tables | Out-String) -replace '[^0-9]', '').Trim()
if (-not $tables) { $tables = "0" }
Log "Tablas en schema mycar=$tables restoreCode=$restoreCode"

$ok = ($restoreCode -eq 0) -and ([int]$tables -gt 0)
$summary = @{
    stamp = $stamp
    dump = [IO.Path]::GetFileName($DumpFile)
    tables_mycar = $tables
    ok = $ok
    container = $ContainerName
    note = "Contenedor desechable; destruir con docker rm -f $ContainerName"
    log = $log
} | ConvertTo-Json
$summaryPath = Join-Path $EvidenceDir "restore_drill_$stamp.json"
Set-Content $summaryPath $summary -Encoding utf8
Log "FIN ok=$ok summary=$summaryPath"
Write-Host "Para destruir: docker rm -f $ContainerName"
if (-not $ok) { exit 2 }
