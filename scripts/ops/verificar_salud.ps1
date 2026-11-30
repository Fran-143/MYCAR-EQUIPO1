# Verificación de salud MyCar (solo lectura). No requiere secretos.
param(
    [string]$BaseUrl = "https://mycar-backend-1dxi.onrender.com",
    [string]$EvidenceDir = ""
)
$ErrorActionPreference = "Stop"
if (-not $EvidenceDir) {
    $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence"
}
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$url = ($BaseUrl.TrimEnd('/')) + "/actuator/health"
try {
    $r = Invoke-WebRequest -Uri $url -TimeoutSec 45 -UseBasicParsing
    $raw = $r.Content
    if ($raw -is [byte[]]) {
        $body = [System.Text.Encoding]::UTF8.GetString($raw)
    } else {
        $body = [string]$raw
    }
    $ok = ($r.StatusCode -eq 200) -and ($body -match '"status"\s*:\s*"UP"')
    $meta = [ordered]@{
        stamp = $stamp
        url = $url
        http = [int]$r.StatusCode
        ok = $ok
        body = $body
        created_utc = (Get-Date).ToUniversalTime().ToString('o')
    } | ConvertTo-Json
    $out = Join-Path $EvidenceDir "health_$stamp.json"
    Set-Content -Path $out -Value $meta -Encoding utf8
    Write-Host "HEALTH ok=$ok http=$($r.StatusCode) body=$body evidence=$out"
    if (-not $ok) { exit 2 }
} catch {
    Write-Host "HEALTH FAIL: $($_.Exception.Message)"
    exit 1
}
