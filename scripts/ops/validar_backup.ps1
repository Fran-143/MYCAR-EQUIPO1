# Valida integridad básica de un dump (existencia, tamaño, encabezado SQL). No imprime filas.
param(
    [Parameter(Mandatory = $true)][string]$DumpFile,
    [string]$EvidenceDir = ""
)
$ErrorActionPreference = "Stop"
if (!(Test-Path -LiteralPath $DumpFile)) { throw "No existe $DumpFile" }
if (-not $EvidenceDir) { $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence" }
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$item = Get-Item -LiteralPath $DumpFile
$head = Get-Content -LiteralPath $DumpFile -TotalCount 5 -ErrorAction Stop
$looksSql = ($head -join "`n") -match "PostgreSQL database dump|CREATE SCHEMA|CREATE TABLE|--"
$result = @{
    file = $item.Name
    bytes = $item.Length
    lastWrite = $item.LastWriteTimeUtc.ToString('o')
    looks_like_pg_dump = [bool]$looksSql
    ok = ($item.Length -gt 1000) -and $looksSql
    created_utc = (Get-Date).ToUniversalTime().ToString('o')
}
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$out = Join-Path $EvidenceDir "validar_backup_$stamp.json"
($result | ConvertTo-Json) | Set-Content $out -Encoding utf8
Write-Host "VALIDAR ok=$($result.ok) bytes=$($result.bytes) evidence=$out"
if (-not $result.ok) { exit 2 }
