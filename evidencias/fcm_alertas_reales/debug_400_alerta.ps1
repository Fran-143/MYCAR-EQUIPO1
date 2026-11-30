$ErrorActionPreference = "Continue"
$base = "https://mycar-backend-1dxi.onrender.com"
$token = (Get-Content (Join-Path $PSScriptRoot ".jwt_qa.tmp") -Raw).Trim()
$h = @{ Authorization = ("Bearer " + $token); "Content-Type" = "application/json" }
$idVeh = 13

function Show-Err([string]$label, [string]$uri, [string]$method, [string]$body) {
    try {
        $r = Invoke-WebRequest -Uri $uri -Method $method -Headers $h -Body $body -UseBasicParsing
        Write-Host "$label OK status=$($r.StatusCode) body=$($r.Content)"
    } catch {
        $resp = $_.Exception.Response
        if ($null -eq $resp) { Write-Host "$label NO_RESP $($_.Exception.Message)"; return }
        $sr = New-Object System.IO.StreamReader($resp.GetResponseStream())
        $txt = $sr.ReadToEnd()
        Write-Host "$label HTTP=$([int]$resp.StatusCode) BODY=$txt"
    }
}

$anular = @{ idOperacion = [guid]::NewGuid().ToString(); motivo = "CORRECCION_FECHA_V52" } | ConvertTo-Json
Show-Err "ANULAR63" "$base/api/v1/rf22/vehiculos/$idVeh/alertas/63/anular" "POST" $anular

$idOp = [guid]::NewGuid().ToString()
$prog = @{
    idOperacion               = $idOp
    codigoTipoMantenimiento   = "CAMBIO_ACEITE"
    criterio                  = "POR_TIEMPO"
    origenCalculo             = "DESDE_MANTENIMIENTO"
    unidadTiempo              = "DIAS"
    cantidadTiempo            = 1
    idMantenimientoReferencia = 35
    fechaBaseConfirmada       = "2026-11-25"
} | ConvertTo-Json
Show-Err "PROG" "$base/api/v1/rf22/vehiculos/$idVeh/alertas" "POST" $prog
