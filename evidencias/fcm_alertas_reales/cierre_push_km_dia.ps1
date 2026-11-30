# Push real por km (ventana diurna Lima). No imprime secretos/JWT.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$out = "$PSScriptRoot"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body (@{
  correo=[string]$j.correo; contrasena=[string]$j.contrasena; idInstalacion=[guid]::NewGuid().ToString()
} | ConvertTo-Json) -TimeoutSec 120
$h = @{ Authorization = "Bearer $($login.accessToken)" }
$idVeh = 13
Write-Host "LOGIN_OK"

$kmCtx = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/kilometraje/actual" -Headers $h -TimeoutSec 60
$kmCtx | ConvertTo-Json -Depth 5 | Set-Content "$out\cierre_km_ctx_antes.json" -Encoding utf8
$kmActual = [int]$kmCtx.kmActual
$idLectura = [long]$kmCtx.idLectura
$versionKm = [int]$kmCtx.versionKm
Write-Host "KM_ANTES=$kmActual lectura=$idLectura ver=$versionKm"

# Programar alerta KM: intervalo 50 → objetivo = kmActual+50
$opProg = [guid]::NewGuid().ToString()
$progBody = @{
  idOperacion = $opProg
  codigoTipoMantenimiento = "CAMBIO_ACEITE"
  criterio = "POR_KILOMETRAJE"
  origenCalculo = "DESDE_HOY"
  intervaloKm = 50
  kmBaseConfirmado = $kmActual
  idLecturaConfirmada = $idLectura
} | ConvertTo-Json
$prog = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas" -Method POST -Headers $h -ContentType "application/json" -Body $progBody -TimeoutSec 90
$prog | ConvertTo-Json -Depth 6 | Set-Content "$out\cierre_prog_km.json" -Encoding utf8
$idAlerta = [long]$prog.idAlerta
Write-Host "ALERTA_ID=$idAlerta estado=$($prog.estado) op=$($prog.idOperacion)"

$det = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas/$idAlerta" -Headers $h -TimeoutSec 60
$det | ConvertTo-Json -Depth 8 | Set-Content "$out\cierre_alerta_antes_km.json" -Encoding utf8
Write-Host "DET_ANTES estado=$($det.estado) kmObj=$($det.kmObjetivo) kmBase=$($det.kmBase)"

# Actualizar km a objetivo+10 (cruza umbral)
$kmNuevo = [int]$det.kmObjetivo + 10
if ($kmNuevo -le $kmActual) { $kmNuevo = $kmActual + 60 }
$opKm = [guid]::NewGuid().ToString()
$kmBody = @{
  idOperacion = $opKm
  kmNuevo = $kmNuevo
  idLecturaBase = $idLectura
  versionBase = $versionKm
} | ConvertTo-Json
$kmRes = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/kilometraje/lecturas" -Method POST -Headers $h -ContentType "application/json" -Body $kmBody -TimeoutSec 90
$kmRes | ConvertTo-Json -Depth 6 | Set-Content "$out\cierre_km_update.json" -Encoding utf8
Write-Host "KM_NUEVO=$kmNuevo estadoOp=$($kmRes.estadoOperacion) idLectura=$($kmRes.idLectura)"

Start-Sleep -Seconds 3
$det2 = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas/$idAlerta" -Headers $h -TimeoutSec 60
$det2 | ConvertTo-Json -Depth 8 | Set-Content "$out\cierre_alerta_despues_km.json" -Encoding utf8
Write-Host "DET_DESPUES estado=$($det2.estado) kmObj=$($det2.kmObjetivo)"

# Bandeja notificaciones (resumen)
try {
  $ban = Invoke-RestMethod -Uri "$base/api/v1/notificaciones?pestana=PENDIENTES&categoria=MANTENIMIENTO" -Headers $h -TimeoutSec 60
  $ban | ConvertTo-Json -Depth 6 | Set-Content "$out\cierre_bandeja_post_km.json" -Encoding utf8
  Write-Host ("BANDEJA_PEND=" + $ban.pendientesGestion + " noLeidas=" + $ban.noLeidas)
} catch {
  Write-Host ("BANDEJA_ERR=" + $_.Exception.Message)
}

@{
  idAlerta = $idAlerta
  estadoAntes = $det.estado
  estadoDespues = $det2.estado
  kmObjetivo = $det.kmObjetivo
  kmAntes = $kmActual
  kmDespues = $kmNuevo
  horaLimaHint = (Get-Date).ToString("u")
} | ConvertTo-Json | Set-Content "$out\cierre_push_km_resumen.json" -Encoding utf8
Write-Host "DONE"
