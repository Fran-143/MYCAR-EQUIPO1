# Programa alerta MANTENIMIENTO con unidad DIAS (post V52) en QA Render.
# No imprime contrasenas ni JWT.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$loginBody = @{
    correo         = [string]$j.correo
    contrasena     = [string]$j.contrasena
    idInstalacion  = [guid]::NewGuid().ToString()
} | ConvertTo-Json
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody
$token = [string]$login.accessToken
$token | Set-Content (Join-Path $PSScriptRoot ".jwt_qa.tmp") -NoNewline
$h = @{ Authorization = "Bearer $token" }
$idVeh = 13

Write-Host "LOGIN_OK"

$ctx = Invoke-RestMethod -Uri "$base/api/v1/rf22/contexto?idVehiculo=$idVeh&codigoTipo=CAMBIO_ACEITE" -Headers $h
$ref = $ctx.referencias | Select-Object -First 1
if (-not $ref) { throw "Sin mantenimiento de referencia CAMBIO_ACEITE" }
Write-Host "REF id=$($ref.idMantenimiento) fecha=$($ref.fechaServicio) km=$($ref.kmServicio) hoy=$($ctx.fechaServidor)"

# Anular alertas erroneas 02/12 (SEMANAS ceil) si siguen anulables
foreach ($idA in @(63, 64)) {
    try {
        $d = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas/$idA" -Headers $h
        Write-Host "DET id=$($d.idAlerta) estado=$($d.estado) unidad=$($d.unidadTiempo) cant=$($d.cantidadTiempo) obj=$($d.fechaObjetivo) ver=$($d.versionFila) anular=$($d.acciones.anular)"
        if ($d.acciones.anular -eq $true) {
            $anularBody = @{
                idOperacion = [guid]::NewGuid().ToString()
                motivo      = "Correccion post-V52: fecha objetivo mal redondeada a SEMANAS"
            } | ConvertTo-Json
            $an = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas/$idA/anular" -Method POST -Headers $h -ContentType "application/json" -Body $anularBody
            Write-Host "ANULADA id=$idA estado=$($an.estado)"
        }
    } catch {
        Write-Host "SKIP_ANULAR id=$idA err=$($_.Exception.Message)"
    }
}

# Objetivo: +1 dia calendario exacto (caso que fallaba sin V52)
$fechaBase = [datetime]::ParseExact([string]$ref.fechaServicio.Substring(0,10), "yyyy-MM-dd", $null)
$cantidadDias = 1
$fechaObj = $fechaBase.AddDays($cantidadDias)
$hoy = [datetime]::ParseExact([string]$ctx.fechaServidor.ToString().Substring(0,10), "yyyy-MM-dd", $null)
if ($fechaObj -le $hoy) {
    $cantidadDias = 2
    $fechaObj = $fechaBase.AddDays($cantidadDias)
}
Write-Host "PROGRAMAR DIAS=$cantidadDias base=$($fechaBase.ToString('yyyy-MM-dd')) obj=$($fechaObj.ToString('yyyy-MM-dd'))"

$idOp = [guid]::NewGuid().ToString()
$progBody = @{
    idOperacion                 = $idOp
    codigoTipoMantenimiento     = "CAMBIO_ACEITE"
    criterio                    = "POR_TIEMPO"
    origenCalculo               = "DESDE_MANTENIMIENTO"
    unidadTiempo                = "DIAS"
    cantidadTiempo              = $cantidadDias
    idMantenimientoReferencia   = [long]$ref.idMantenimiento
    fechaBaseConfirmada         = $fechaBase.ToString("yyyy-MM-dd")
} | ConvertTo-Json

try {
    $resp = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas" -Method POST -Headers $h -ContentType "application/json" -Body $progBody
    Write-Host "PROGRAMADA idAlerta=$($resp.idAlerta) estado=$($resp.estado) op=$($resp.idOperacion)"
} catch {
    $msg = $_.Exception.Message
    if ($_.ErrorDetails.Message) { $msg = $_.ErrorDetails.Message }
    Write-Host "PROGRAMAR_FAIL $msg"
    # si conflicto, intentar con +10 DIAS (no multiplo de 7) sobre tipo OTRO no
    throw
}

$lista = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas" -Headers $h
Write-Host "ALERTAS_TOTAL=$($lista.alertas.Count)"
$lista.alertas | Where-Object { $_.codigoTipo -eq "CAMBIO_ACEITE" -or $_.fechaObjetivo -like "2026-11-*" } | ForEach-Object {
    Write-Host "a id=$($_.idAlerta) tipo=$($_.codigoTipo) estado=$($_.estado) obj=$($_.fechaObjetivo)"
}
