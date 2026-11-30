# RF62 E2E con vehículo ficticio desechable. No toca QAA101.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$outDir = "$PSScriptRoot"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$loginBody = @{
  correo = [string]$j.correo
  contrasena = [string]$j.contrasena
  idInstalacion = [guid]::NewGuid().ToString()
} | ConvertTo-Json
Write-Host "LOGIN..."
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody -TimeoutSec 120
$h = @{ Authorization = "Bearer $($login.accessToken)" }
Write-Host "LOGIN_OK"

$prefsAntes = Invoke-RestMethod -Uri "$base/api/v1/preferencias-notificacion" -Headers $h -TimeoutSec 60
$rf43Antes = $null
try {
  $rf43Antes = Invoke-RestMethod -Uri "$base/api/v1/recordatorios-km" -Headers $h -TimeoutSec 60
} catch { Write-Host "RF43_LIST_WARN $($_.Exception.Message)" }

$cupo = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/cupo-registro" -Headers $h -TimeoutSec 60
Write-Host ("CUPO " + ($cupo | ConvertTo-Json -Compress))

$vehAntes = Invoke-RestMethod -Uri "$base/api/v1/vehiculos?filtro=ACTIVO" -Headers $h -TimeoutSec 60
$idsAntes = @($vehAntes.vehiculos | ForEach-Object { $_.idVehiculo })
Write-Host ("VEH_ANTES=" + ($idsAntes -join ","))

$placa = "ZZ" + (Get-Random -Minimum 1000 -Maximum 9999)
$idOpReg = [guid]::NewGuid().ToString()
$regBody = @{
  idOperacion = $idOpReg
  marca = "Toyota"
  modelo = "RF62Disp"
  usoVehiculoCodigo = "PARTICULAR"
  placa = $placa
  anioFabricacion = 2020
  color = "Blanco"
  idTipoMotor = 1
  idCombustible = 1
  kilometrajeInicial = 1000
  numeroVin = $null
  numeroSerie = $null
  numeroMotor = $null
  idTipoAceite = 1
  tipoMotorOtro = $null
  combustibleOtro = $null
  tipoAceiteOtro = $null
} | ConvertTo-Json
Write-Host "REGISTRO placa=$placa"
try {
  $reg = Invoke-RestMethod -Uri "$base/api/v1/vehiculos" -Method POST -Headers $h -ContentType "application/json" -Body $regBody -TimeoutSec 120
} catch {
  Write-Host "REG_ERR $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  throw
}
$reg | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_reg.json" -Encoding utf8
$idVeh = $reg.idVehiculo
if (-not $idVeh) { $idVeh = $reg.vehiculo.idVehiculo }
Write-Host "ID_VEH=$idVeh estado=$($reg.estado)"

# KM update
$idOpKm = [guid]::NewGuid().ToString()
$kmBody = @{ idOperacion = $idOpKm; valorKm = 1500; fechaLecturaLocal = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss") } | ConvertTo-Json
try {
  $km = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/kilometraje" -Method POST -Headers $h -ContentType "application/json" -Body $kmBody -TimeoutSec 90
  Write-Host ("KM_OK " + ($km | ConvertTo-Json -Compress))
} catch { Write-Host "KM_WARN $($_.Exception.Message)"; if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message } }

# RF43 config específica
try {
  $cfgBody = @{ frecuenciaKm = 500; estado = "ACTIVO" } | ConvertTo-Json
  $cfg = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/recordatorio-km" -Method PUT -Headers $h -ContentType "application/json" -Body $cfgBody -TimeoutSec 90
  Write-Host ("RF43_OK " + ($cfg | ConvertTo-Json -Compress))
} catch {
  Write-Host "RF43_WARN $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
}

# Preparar eliminación
$prep = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/eliminacion/preparar" -Method POST -Headers $h -TimeoutSec 90
$prep | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_prep.json" -Encoding utf8
Write-Host ("PREP version=$($prep.versionRegistro) deps=" + ($prep.dependencias | ConvertTo-Json -Compress))

$idOpElim = [guid]::NewGuid().ToString()
$elimBody = @{ idOperacion = $idOpElim; versionRegistro = $prep.versionRegistro } | ConvertTo-Json
$elim = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/eliminacion/confirmar" -Method POST -Headers $h -ContentType "application/json" -Body $elimBody -TimeoutSec 120
$elim | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_elim.json" -Encoding utf8
Write-Host ("ELIM " + ($elim | ConvertTo-Json -Compress))

# Preferencias globales deben permanecer
$prefsDespues = Invoke-RestMethod -Uri "$base/api/v1/preferencias-notificacion" -Headers $h -TimeoutSec 60
Write-Host ("RF48_ANTES permiso=$($prefsAntes.permisoDispositivo) mant=$($prefsAntes.mantenimiento)")
Write-Host ("RF48_DESP permiso=$($prefsDespues.permisoDispositivo) mant=$($prefsDespues.mantenimiento)")

$vehDesp = Invoke-RestMethod -Uri "$base/api/v1/vehiculos?filtro=ACTIVO" -Headers $h -TimeoutSec 60
$idsDesp = @($vehDesp.vehiculos | ForEach-Object { $_.idVehiculo })
Write-Host ("VEH_DESP=" + ($idsDesp -join ","))
if ($idsDesp -contains $idVeh) { Write-Host "FAIL vehiculo sigue activo" } else { Write-Host "OK vehiculo fuera de activos" }
foreach ($id in $idsAntes) {
  if ($idsDesp -notcontains $id) { Write-Host "FAIL otro vehiculo perdido id=$id" }
}

# Re-registro misma placa
$idOpReg2 = [guid]::NewGuid().ToString()
$regBody2 = $regBody | ConvertFrom-Json
$regBody2.idOperacion = $idOpReg2
$regBody2.placa = $placa
$regBody2Json = $regBody2 | ConvertTo-Json
Write-Host "RE-REG placa=$placa"
try {
  $reg2 = Invoke-RestMethod -Uri "$base/api/v1/vehiculos" -Method POST -Headers $h -ContentType "application/json" -Body $regBody2Json -TimeoutSec 120
  $reg2 | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_rereg.json" -Encoding utf8
  $idVeh2 = $reg2.idVehiculo
  if (-not $idVeh2) { $idVeh2 = $reg2.vehiculo.idVehiculo }
  Write-Host "RE-REG_OK id=$idVeh2"
} catch {
  Write-Host "RE-REG_ERR $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  $idVeh2 = $null
}

@{
  placa = $placa
  idEliminado = $idVeh
  idNuevo = $idVeh2
  rf48Antes = $prefsAntes
  rf48Despues = $prefsDespues
  prep = $prep
  elim = $elim
} | ConvertTo-Json -Depth 8 | Set-Content "$outDir\rf62_e2e_summary.json" -Encoding utf8
Write-Host "E2E_DONE"
