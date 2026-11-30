# Resumen de observabilidad (requiere MYCAR_CRON_SECRET en entorno, nunca en repo).
# Si el endpoint aún no está desplegado en Render, fallará — esperado hasta autorización de deploy.
param(
    [string]$BaseUrl = "https://mycar-backend-1dxi.onrender.com",
    [string]$EvidenceDir = ""
)
$ErrorActionPreference = "Stop"
$secret = $env:MYCAR_CRON_SECRET
if (-not $secret) { throw "Define MYCAR_CRON_SECRET en el entorno (no lo pegues en chat ni en git)." }
if (-not $EvidenceDir) { $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence" }
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$url = ($BaseUrl.TrimEnd('/')) + "/api/v1/interno/observabilidad/resumen"
$headers = @{ "X-MyCar-Cron-Secret" = $secret }
try {
    $r = Invoke-RestMethod -Uri $url -Headers $headers -TimeoutSec 60 -Method Get
    # Sanitizar: no persistir secretos; el JSON de respuesta no debe traer PII.
    $path = Join-Path $EvidenceDir "observabilidad_resumen_$stamp.json"
    ($r | ConvertTo-Json -Depth 6) | Set-Content -Path $path -Encoding utf8
    Write-Host "RESUMEN OK evidence=$path"
    Write-Host ("outbox=" + ($r.outbox | ConvertTo-Json -Compress))
} catch {
    Write-Host "RESUMEN FAIL (si es 404/403 en prod: endpoint PENDIENTE DE DEPLOY): $($_.Exception.Message)"
    exit 1
}
