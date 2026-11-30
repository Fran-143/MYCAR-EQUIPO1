$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$j = Get-Content "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json" -Raw | ConvertFrom-Json
$loginBody = @{ correo = [string]$j.correo; contrasena = [string]$j.contrasena; idInstalacion = [guid]::NewGuid().ToString() } | ConvertTo-Json
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody
$token = [string]$login.accessToken
$h = @{ Authorization = ("Bearer " + $token); "Content-Type" = "application/json" }
# DIAS=10 => 2026-12-05 (exacto; no multiplo de 7) — distinto de alerta 66
$prog = @{
    idOperacion               = [guid]::NewGuid().ToString()
    codigoTipoMantenimiento   = "CAMBIO_ACEITE"
    criterio                  = "POR_TIEMPO"
    origenCalculo             = "DESDE_MANTENIMIENTO"
    unidadTiempo              = "DIAS"
    cantidadTiempo            = 10
    idMantenimientoReferencia = 35
    fechaBaseConfirmada       = "2026-11-25"
} | ConvertTo-Json
$r = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/13/alertas" -Method POST -Headers $h -Body $prog
Write-Host "PROGRAMADA idAlerta=$($r.idAlerta) estado=$($r.estado)"
$det = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/13/alertas/$($r.idAlerta)" -Headers @{ Authorization = ("Bearer " + $token) }
Write-Host "DET unidad=$($det.unidadTiempo) cant=$($det.cantidadTiempo) base=$($det.fechaBase) obj=$($det.fechaObjetivo)"
