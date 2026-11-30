$ErrorActionPreference = "Continue"
$base = "https://mycar-backend-1dxi.onrender.com"
$token = (Get-Content (Join-Path $PSScriptRoot ".jwt_qa.tmp") -Raw).Trim()
$h = @{ Authorization = ("Bearer " + $token); "Content-Type" = "application/json" }
$idVeh = 13

function Show-Err([string]$label, [string]$uri, [string]$body) {
    try {
        $r = Invoke-WebRequest -Uri $uri -Method POST -Headers $h -Body $body -UseBasicParsing
        Write-Host "$label OK $($r.Content)"
    } catch {
        $resp = $_.Exception.Response
        if ($null -eq $resp) { Write-Host "$label NO_RESP $($_.Exception.Message)"; return }
        $sr = New-Object System.IO.StreamReader($resp.GetResponseStream())
        Write-Host "$label HTTP=$([int]$resp.StatusCode) BODY=$($sr.ReadToEnd())"
    }
}

$anular = @{ idOperacion = [guid]::NewGuid().ToString(); motivo = "CORRECCION_FECHA_V52" } | ConvertTo-Json
Show-Err "ANULAR64" "$base/api/v1/rf22/vehiculos/$idVeh/alertas/64/anular" $anular

$cases = @(
    @{ u = "DIAS"; c = 1; tipo = "CAMBIO_ACEITE"; ref = 35 },
    @{ u = "DIAS"; c = 10; tipo = "CAMBIO_ACEITE"; ref = 35 },
    @{ u = "DIAS"; c = 10; tipo = "REVISION_FRENOS"; ref = 35 },
    @{ u = "SEMANAS"; c = 2; tipo = "CAMBIO_ACEITE"; ref = 35 }
)
foreach ($x in $cases) {
    $prog = @{
        idOperacion               = [guid]::NewGuid().ToString()
        codigoTipoMantenimiento   = $x.tipo
        criterio                  = "POR_TIEMPO"
        origenCalculo             = "DESDE_MANTENIMIENTO"
        unidadTiempo              = $x.u
        cantidadTiempo            = $x.c
        idMantenimientoReferencia = $x.ref
        fechaBaseConfirmada       = "2026-11-25"
    } | ConvertTo-Json
    Show-Err ("PROG_" + $x.u + "_" + $x.c + "_" + $x.tipo) "$base/api/v1/rf22/vehiculos/$idVeh/alertas" $prog
}
